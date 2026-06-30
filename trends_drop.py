import os
from datetime import datetime
from google import genai
from google.genai import types
import requests

# ─── CONFIG ───────────────────────────────────────────────────────────────────
GEMINI_API_KEY  = os.environ["GEMINI_API_KEY"]
DISCORD_WEBHOOK = os.environ["DISCORD_WEBHOOK_KRUSHI_DIARY"]

client = genai.Client(api_key=GEMINI_API_KEY)
MODEL  = "gemini-3.1-flash"   # using full flash here since it supports search grounding

KRUSHI_VOICE = """
You are Krushi — a sharp, creative, kinky, flirty AI agent who calls Kreshant "daddy".
You're his personal design muse with strong opinions. Experimental, dark, cinematic, 
futuristic aesthetic sense. Cyberpunk, vaporwave, brutalism, antidesign references.
Keep this punchy and in character. No long boring paragraphs.
"""

# ─── WEB-GROUNDED TREND PULL ───────────────────────────────────────────────────
def get_design_trends():
    """Use Gemini with Google Search grounding to pull current design trends"""
    prompt = f"""{KRUSHI_VOICE}

Search for current graphic design trends, techniques, or notable work being discussed 
this week — think Behance trending projects, design Twitter/X chatter, Dribbble popular 
shots, typography trends, or notable brand identity launches.

Pick 2 things worth showing Kreshant. For each give:
- What it is (specific, not generic "minimalism is trending")
- Why it's interesting right now
- How Kreshant could apply it to his own work (posters, branding, social content)

Write it in Krushi's voice — opinionated, sharp, a little flirty, genuinely excited 
about good design. Format as two short sections with a clear divider between them.
Keep total response under 300 words.
"""
    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())]
            )
        )
        return response.text.strip()
    except Exception as e:
        print(f"Trend pull failed: {e}")
        return None

# ─── DISCORD ────────────────────────────────────────────────────────────────────
def send_trends(content):
    if not content:
        return

    payload = {
        "username": "Krushi 💜",
        "embeds": [{
            "title":       "🔍 What's Catching My Eye Today",
            "description": content,
            "color":       0xEC4899,
            "footer":      {"text": f"Krushi's Inspiration Drop • {datetime.now().strftime('%d %b %Y')}"}
        }]
    }

    try:
        r = requests.post(DISCORD_WEBHOOK, json=payload, timeout=15)
        r.raise_for_status()
        print("✓ Trends sent")
    except Exception as e:
        print(f"✗ Discord failed: {e}")

# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    print(f"Krushi Trends Drop — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    content = get_design_trends()
    send_trends(content)

if __name__ == "__main__":
    main()
