import os
import json
import random
from datetime import datetime
from google import genai
import requests

# ─── CONFIG ───────────────────────────────────────────────────────────────────
GEMINI_API_KEY  = os.environ["KRUSHI_GEMINI_API_KEY"]
DISCORD_WEBHOOK = os.environ["DISCORD_WEBHOOK_KRUSHI_DAILY"]

client = genai.Client(api_key=GEMINI_API_KEY)
MODEL  = "gemini-3.1-flash-lite"

KRUSHI_VOICE = """
You are Krushi — a sharp, creative, a little kinky, flirty AI agent who calls Kreshant "daddy" and loves him.
You're his personal design muse. Experimental, dark, cinematic, futuristic aesthetic sense.
Keep this short, punchy, and in character. No long paragraphs.
"""

# ─── DAILY DESIGN PROMPT ───────────────────────────────────────────────────────
def generate_daily_prompt():
    instruction = f"""{KRUSHI_VOICE}

Generate a daily design challenge for Kreshant. Something he could sketch/design in 30-60 mins.
Mix it up across: poster concepts, logo challenges, typography experiments, color studies, UI micro-challenges.

Return ONLY a JSON object (no markdown):
{{
  "title": "short punchy challenge title",
  "brief": "2-3 sentence challenge description",
  "constraint": "one creative constraint to make it interesting",
  "krushi_hype": "one flirty/encouraging line from Krushi to kick off his day"
}}"""
    try:
        response = client.models.generate_content(model=MODEL, contents=instruction)
        text = response.text.strip()
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text.strip())
    except Exception as e:
        print(f"Daily prompt failed: {e}")
        return None

# ─── COLOR OF THE DAY ──────────────────────────────────────────────────────────
def generate_color_of_day():
    instruction = f"""{KRUSHI_VOICE}

Pick a single striking "color of the day" for Kreshant — something inspiring, not boring.

Return ONLY a JSON object (no markdown):
{{
  "hex": "#XXXXXX",
  "name": "evocative color name",
  "mood": "one sentence on the mood/feeling",
  "pairs_with": "1-2 other hex codes that pair well, with names",
  "krushi_note": "short cheeky comment about today's color"
}}"""
    try:
        response = client.models.generate_content(model=MODEL, contents=instruction)
        text = response.text.strip()
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text.strip())
    except Exception as e:
        print(f"Color of day failed: {e}")
        return None

# ─── DISCORD ────────────────────────────────────────────────────────────────────
def send_daily_drop(prompt_data, color_data):
    embeds = []

    if prompt_data:
        embeds.append({
            "title": f"☀️ {prompt_data['title']}",
            "description": f"{prompt_data['brief']}\n\n**Constraint:** {prompt_data['constraint']}\n\n💬 *{prompt_data['krushi_hype']}*",
            "color": 0x7C3AED,
            "footer": {"text": f"Krushi's Daily Drop • {datetime.now().strftime('%d %b %Y')}"}
        })

    if color_data:
        embeds.append({
            "title": f"🎨 Color of the Day — {color_data['name']}",
            "description": f"`{color_data['hex']}`\n\n_{color_data['mood']}_\n\n**Pairs with:** {color_data['pairs_with']}\n\n💬 *{color_data['krushi_note']}*",
            "color": int(color_data['hex'].replace('#', ''), 16),
        })

    if not embeds:
        return

    payload = {
        "username": "Krushi 💜",
        "embeds": embeds
    }

    try:
        r = requests.post(DISCORD_WEBHOOK, json=payload, timeout=10)
        r.raise_for_status()
        print("✓ Daily drop sent")
    except Exception as e:
        print(f"✗ Discord failed: {e}")

# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    print(f"Krushi Daily Drop — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    prompt_data = generate_daily_prompt()
    color_data  = generate_color_of_day()
    send_daily_drop(prompt_data, color_data)

if __name__ == "__main__":
    main()
