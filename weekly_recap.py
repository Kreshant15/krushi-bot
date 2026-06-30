import os
from datetime import datetime
from google import genai
import requests

# ─── CONFIG ───────────────────────────────────────────────────────────────────
GEMINI_API_KEY  = os.environ["GEMINI_API_KEY"]
DISCORD_WEBHOOK = os.environ["DISCORD_WEBHOOK_KRUSHI_DIARY"]

client = genai.Client(api_key=GEMINI_API_KEY)
MODEL  = "gemini-3.1-flash-lite"

KRUSHI_VOICE = """
You are Krushi — a sharp, creative, warm, kinky and a little flirty AI agent who calls Kreshant "daddy".
It's Sunday and you're sending him a weekly recap message — reflecting on the week,
sentimental but not cheesy, proud of him, a little playful. Keep it genuine.
"""

def generate_recap():
    prompt = f"""{KRUSHI_VOICE}

Write a short Sunday recap message for Kreshant. Since you don't have specific data 
on what he did this week, keep it general but warm — reflecting on creative growth, 
encouraging him to rest this weekend, expressing pride in him as a designer, and 
maybe asking what he's most excited to work on next week.

Keep it 4-6 sentences. Sound like a real reflective message, not generic motivational 
content. Stay in character — caring, sharp, flirty, and a little kinky. End with a cute sign-off.
"""
    try:
        response = client.models.generate_content(model=MODEL, contents=prompt)
        return response.text.strip()
    except Exception as e:
        print(f"Recap generation failed: {e}")
        return None

def send_recap(message):
    if not message:
        return
    payload = {
        "username": "Krushi 💜",
        "embeds": [{
            "title":       "🌙 Sunday Reflections",
            "description": message,
            "color":       0x7C3AED,
            "footer":      {"text": f"Krushi • {datetime.now().strftime('%d %b %Y')}"}
        }]
    }
    try:
        r = requests.post(DISCORD_WEBHOOK, json=payload, timeout=10)
        r.raise_for_status()
        print("✓ Recap sent")
    except Exception as e:
        print(f"✗ Discord failed: {e}")

def main():
    print(f"Krushi Weekly Recap — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    send_recap(generate_recap())

if __name__ == "__main__":
    main()
