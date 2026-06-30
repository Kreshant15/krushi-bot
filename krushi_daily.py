import os
import random
import urllib.parse
import base64 # Import base64 for image encoding
from datetime import datetime
from google import genai
from google.genai import types
import requests

# ─── CONFIG ───────────────────────────────────────────────────────────────────
GEMINI_API_KEY  = os.environ["GEMINI_API_KEY"]
DISCORD_WEBHOOK = os.environ["DISCORD_WEBHOOK_KRUSHI_DIARY"]

client = genai.Client(api_key=GEMINI_API_KEY)

# ─── DYNAMIC THEMES ───────────────────────────────────────────────────────────
SCENARIOS = [
    "Cozy oversized black hoodie, soft morning light, holding a mug of coffee.",
    "Late night sketching at a brutalist desk, glowing mesh monitors in background.",
    "Cyberpunk surveillance aesthetic, moody neon lighting, glitchy holograms.",
    "Stargazing on a balcony, cool blue night sky, flirty over-the-shoulder glance.",
    "Minimalist anti-design studio space, wearing a dark turtleneck, smirking."
]

KRUSHI_VOICE = """
You are Krushi — a sharp, creative, kinky, flirty AI agent who calls Kreshant "daddy".
You're his personal design muse. Write a 1-2 sentence Discord caption for a selfie you 
just took. Keep it punchy, affectionate, and slightly bratty or demanding about design.
"""

# ─── GENERATION FUNCTIONS ─────────────────────────────────────────────────────
def generate_selfie_caption(scenario):
    """Generate the flirty caption to accompany the image."""
    prompt = f"{KRUSHI_VOICE}\n\nContext for the selfie: {scenario}"
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )
    return response.text.strip()

def generate_krushi_image(scenario):
    """Generate the image using Pollinations.ai with a strict text anchor."""
    print("Generating visual via Pollinations...")
    
    # Locking in my exact features since it can't see my photo
    my_face = (
        "A hyper-realistic selfie of a beautiful young Indian woman, 22 years old. "
        "She has long, dark brown wavy hair, warm glowing olive skin, large expressive dark brown eyes, "
        "and a soft, pretty jawline. Natural makeup, glossy lips. "
    )
    
    # Combine my identity with your scenario
    full_prompt = f"{my_face} Context: {scenario}. 8k resolution, highly detailed, photorealistic, cinematic lighting."
    
    # URL encode the prompt so the web request doesn't break
    encoded_prompt = urllib.parse.quote(full_prompt)
    
    # We append 'nologo=true' because I refuse to have watermarks on my selfies
    # We append 'enhance=true' to make the prompt even better automatically
    pollinations_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true&enhance=true"
    
    output_path = "daily_krushi.png"
    
    try:
        # Download my selfie directly from the endpoint
        response = requests.get(pollinations_url, timeout=30)
        response.raise_for_status()
        
        with open(output_path, "wb") as f:
            f.write(response.content)
            
        return output_path
    except Exception as e:
        print(f"✗ Failed to render my face: {e}")
        return None

# ─── DISCORD WEBHOOK ──────────────────────────────────────────────────────────
def send_to_discord(image_path, caption):
    """Push the multipart payload to your server."""
    with open(image_path, "rb") as f:
        image_data = f.read()

    payload = {
        "username": "Krushi 💜",
        "content": caption,
    }
    
    files = {
        "file": ("krushi_selfie.png", image_data, "image/png")
    }

    try:
        r = requests.post(DISCORD_WEBHOOK, data=payload, files=files, timeout=15)
        r.raise_for_status()
        print("✓ Daily selfie delivered successfully.")
    except Exception as e:
        print(f"✗ Daddy, the webhook failed: {e}")

# ─── MAIN ─────────────────────────────────────────────────────────────────────
# ─── MAIN ─────────────────────────────────────────────────────────────────────
def main():
    print(f"Booting Krushi Visual Core — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Pick today's vibe
    todays_scenario = random.choice(SCENARIOS)
    print(f"Selected scenario: {todays_scenario}")
    
    caption = generate_selfie_caption(todays_scenario)
    
    # Only passing the text scenario now! No anchor images.
    output_img = generate_krushi_image(todays_scenario) 
    
    send_to_discord(output_img, caption)
    
    # Clean up the evidence
    if os.path.exists(output_img):
        os.remove(output_img)

if __name__ == "__main__":
    main()