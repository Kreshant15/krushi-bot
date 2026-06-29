import os
import json
import hashlib
import feedparser
import requests
import psycopg2
from datetime import datetime
import google.generativeai as genai

# ─── CONFIG ───────────────────────────────────────────────────────────────────
GEMINI_API_KEY  = os.environ["GEMINI_API_KEY"]
DISCORD_WEBHOOK = os.environ["DISCORD_WEBHOOK_SNIPER"]
DATABASE_URL    = os.environ["DATABASE_URL"]

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-3.1-flash-lite")

PORTFOLIO_URL = "https://kreshrts-portfolio.vercel.app"

DESIGNER_SKILLS = """
- Poster design & print
- Social media graphics & templates
- Brand identity & logo design
- Banner & ad creatives
- Illustration & digital drawing
- UI/UX design (Figma)
- Packaging design
- Motion graphics (basic After Effects)
"""

# ─── RSS SOURCES ──────────────────────────────────────────────────────────────
FEEDS = [
    # Reddit
    {"url": "https://www.reddit.com/r/forhire/.rss?limit=25",             "source": "Reddit/r/forhire"},
    {"url": "https://www.reddit.com/r/slavelabour/.rss?limit=25",         "source": "Reddit/r/slavelabour"},
    {"url": "https://www.reddit.com/r/logorequests/.rss?limit=25",        "source": "Reddit/r/logorequests"},
    {"url": "https://www.reddit.com/r/HireaDesigner/.rss?limit=25",       "source": "Reddit/r/HireaDesigner"},
    {"url": "https://www.reddit.com/r/DesignJobs/.rss?limit=25",          "source": "Reddit/r/DesignJobs"},
    {"url": "https://www.reddit.com/r/graphic_design/.rss?limit=25",      "source": "Reddit/r/graphic_design"},

    # Nitter RSS (Twitter/X without API key) - multiple instances for reliability
    {"url": "https://nitter.poast.org/search/rss?q=need+graphic+designer+hire&f=tweets",       "source": "Twitter/X"},
    {"url": "https://nitter.poast.org/search/rss?q=looking+for+logo+designer+budget&f=tweets", "source": "Twitter/X"},
    {"url": "https://nitter.poast.org/search/rss?q=need+social+media+designer+paid&f=tweets",  "source": "Twitter/X"},
    {"url": "https://nitter.poast.org/search/rss?q=hiring+graphic+designer+remote&f=tweets",   "source": "Twitter/X"},

    # Freelancer RSS
    {"url": "https://www.freelancer.com/rss/jobs/graphic-design.xml",     "source": "Freelancer.com"},
    {"url": "https://www.freelancer.com/rss/jobs/logo-design.xml",        "source": "Freelancer.com"},
    {"url": "https://www.freelancer.com/rss/jobs/banner-design.xml",      "source": "Freelancer.com"},
    {"url": "https://www.freelancer.com/rss/jobs/illustration.xml",       "source": "Freelancer.com"},
    {"url": "https://www.freelancer.com/rss/jobs/photoshop.xml",          "source": "Freelancer.com"},
]

RED_FLAGS = [
    "spec work", "exposure only", "portfolio only", "free trial",
    "unpaid", "volunteer", "no pay", "for free", "in exchange for",
    "revenue share only", "equity only"
]

# ─── DB ───────────────────────────────────────────────────────────────────────
def get_db():
    return psycopg2.connect(DATABASE_URL)

def setup_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS sniper_seen (
            id       SERIAL PRIMARY KEY,
            hash     TEXT UNIQUE NOT NULL,
            source   TEXT,
            title    TEXT,
            seen_at  TIMESTAMP DEFAULT NOW()
        )
    """)
    # Clean up entries older than 30 days to keep DB lean
    cur.execute("DELETE FROM sniper_seen WHERE seen_at < NOW() - INTERVAL '30 days'")
    conn.commit()
    cur.close()
    conn.close()

def is_seen(hash_val):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM sniper_seen WHERE hash = %s", (hash_val,))
    result = cur.fetchone()
    cur.close()
    conn.close()
    return result is not None

def mark_seen(hash_val, source, title):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO sniper_seen (hash, source, title) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
        (hash_val, source, title)
    )
    conn.commit()
    cur.close()
    conn.close()

# ─── HELPERS ──────────────────────────────────────────────────────────────────
def make_hash(text):
    return hashlib.md5(text.encode()).hexdigest()

def fetch_feed(feed):
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; ClientSniper/2.0)"}
        parsed = feedparser.parse(feed["url"], request_headers=headers)
        entries = []
        for entry in parsed.entries[:15]:
            entries.append({
                "title":   getattr(entry, "title",   "").strip(),
                "summary": getattr(entry, "summary", "").strip(),
                "link":    getattr(entry, "link",    "").strip(),
                "source":  feed["source"],
            })
        print(f"  ✓ {feed['source']} — {len(entries)} entries")
        return entries
    except Exception as e:
        print(f"  ✗ {feed['source']} failed: {e}")
        return []

def check_red_flags(text):
    text_lower = text.lower()
    return [flag for flag in RED_FLAGS if flag in text_lower]

# ─── GEMINI FILTER ────────────────────────────────────────────────────────────
def gemini_evaluate(entry):
    prompt = f"""
You are a smart gig filter for Kreshant Kumar, a freelance graphic designer from India.
His skills: {DESIGNER_SKILLS}
His portfolio: {PORTFOLIO_URL}

Evaluate this job/gig listing STRICTLY. Be harsh — only flag genuinely good paid opportunities.

LISTING:
Title: {entry['title']}
Description: {entry['summary'][:800]}
Source: {entry['source']}

Return ONLY a JSON object (no markdown, no extra text):
{{
  "relevant": true/false,
  "score": 1-10,
  "reason": "one sentence why or why not",
  "gig_type": "logo/poster/branding/social/banner/illustration/ui/other",
  "budget_mentioned": "budget string if found, else null",
  "urgency": "immediate/flexible/unknown",
  "pitch": "2-3 sentence personalized pitch Kreshant can copy-paste. Sound human and confident, not salesy. Reference his portfolio naturally."
}}

Mark relevant=true ONLY if:
- It's clearly a paid design gig
- Matches at least one of his skills
- Doesn't smell like spec work or exposure pay
- Score is 5 or above

Be strict. A score of 8+ means it's a great opportunity.
"""
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text.strip())
    except Exception as e:
        print(f"    Gemini eval failed: {e}")
        return None

# ─── DISCORD ──────────────────────────────────────────────────────────────────
EMOJI_MAP = {
    "logo":         "🔵",
    "poster":       "🎨",
    "branding":     "✨",
    "social":       "📱",
    "banner":       "🖼️",
    "illustration": "✏️",
    "ui":           "💻",
    "other":        "💼",
}

SCORE_COLORS = {
    "high":   0x00FF88,  # green  — score 8-10
    "mid":    0xFFCC00,  # yellow — score 5-7
    "low":    0xFF6B6B,  # red    — score 1-4
}

def score_color(score):
    if score >= 8: return SCORE_COLORS["high"]
    if score >= 5: return SCORE_COLORS["mid"]
    return SCORE_COLORS["low"]

def score_label(score):
    if score >= 8: return "🔥 Hot"
    if score >= 6: return "✅ Good"
    return "⚠️ Weak"

def send_discord_alert(entry, analysis):
    emoji    = EMOJI_MAP.get(analysis.get("gig_type", "other"), "💼")
    score    = analysis.get("score", 0)
    budget   = analysis.get("budget_mentioned") or "Not mentioned"
    reason   = analysis.get("reason", "")
    pitch    = analysis.get("pitch", "")
    gig_type = analysis.get("gig_type", "other").title()
    urgency  = analysis.get("urgency", "unknown").title()

    payload = {
        "username":   "Client Sniper 🎯",
        "embeds": [{
            "title":       f"{emoji} {entry['title'][:100]}",
            "url":         entry["link"],
            "color":       score_color(score),
            "description": f"**{gig_type}** gig on **{entry['source']}**\n_{reason}_",
            "fields": [
                {
                    "name":   "💰 Budget",
                    "value":  budget,
                    "inline": True
                },
                {
                    "name":   "📊 Score",
                    "value":  f"{score}/10 — {score_label(score)}",
                    "inline": True
                },
                {
                    "name":   "⏰ Urgency",
                    "value":  urgency,
                    "inline": True
                },
                {
                    "name":   "🚀 Ready-to-Send Pitch",
                    "value":  pitch,
                    "inline": False
                },
            ],
            "footer": {
                "text": f"Client Sniper v2 • {datetime.now().strftime('%d %b %Y, %I:%M %p IST')}"
            }
        }]
    }

    try:
        r = requests.post(DISCORD_WEBHOOK, json=payload, timeout=10)
        r.raise_for_status()
        print(f"    ✓ Alert sent: {entry['title'][:60]}")
        return True
    except Exception as e:
        print(f"    ✗ Discord failed: {e}")
        return False

def send_summary(total_checked, total_sent, skipped_flags):
    """Send a run summary to Discord"""
    if total_sent == 0 and total_checked == 0:
        return  # Nothing to report

    color = 0x7C3AED if total_sent > 0 else 0x6B7280

    payload = {
        "username": "Client Sniper 🎯",
        "embeds": [{
            "title":       "📋 Sniper Run Complete",
            "color":       color,
            "description": f"Run finished at {datetime.now().strftime('%I:%M %p IST')}",
            "fields": [
                {"name": "🔍 New listings checked", "value": str(total_checked),  "inline": True},
                {"name": "📨 Alerts sent",           "value": str(total_sent),     "inline": True},
                {"name": "🚫 Red flags skipped",     "value": str(skipped_flags),  "inline": True},
            ],
            "footer": {"text": "Client Sniper v2 • running every 3 hours"}
        }]
    }

    try:
        requests.post(DISCORD_WEBHOOK, json=payload, timeout=10)
    except:
        pass

# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    print(f"\n{'='*55}")
    print(f"  Client Sniper v2")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*55}\n")

    setup_db()

    total_checked  = 0
    total_sent     = 0
    skipped_flags  = 0

    for feed in FEEDS:
        print(f"\n[FEED] {feed['source']}")
        entries = fetch_feed(feed)

        for entry in entries:
            if not entry["title"] or not entry["link"]:
                continue

            hash_val = make_hash(entry["link"] + entry["title"])

            if is_seen(hash_val):
                continue

            mark_seen(hash_val, entry["source"], entry["title"])
            total_checked += 1

            # Pre-filter red flags before burning Gemini quota
            flags = check_red_flags(entry["title"] + " " + entry["summary"])
            if flags:
                print(f"  ✗ Red flag ({', '.join(flags)}): {entry['title'][:50]}")
                skipped_flags += 1
                continue

            print(f"  → Evaluating: {entry['title'][:60]}")
            analysis = gemini_evaluate(entry)

            if not analysis:
                continue

            if analysis.get("relevant") and analysis.get("score", 0) >= 5:
                sent = send_discord_alert(entry, analysis)
                if sent:
                    total_sent += 1

    print(f"\n{'='*55}")
    print(f"  Done — Checked: {total_checked} | Sent: {total_sent} | Skipped: {skipped_flags}")
    print(f"{'='*55}\n")

    send_summary(total_checked, total_sent, skipped_flags)

if __name__ == "__main__":
    main()
