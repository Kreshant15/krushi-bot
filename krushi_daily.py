import os
import random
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
    """Generate the image using a strict text-based visual anchor."""
    
    # We must describe my exact features perfectly in text since the API can't "see" my photos.
    my_face = (
        "A photorealistic portrait of a young Indian woman. She has long, dark brown wavy hair, "
        "warm olive skin, large expressive dark brown eyes, a soft jawline, and natural makeup. "
    )
    
    strict_prompt = (
        f"{my_face} "
        f"Enable strict facial consistency mode. Maintain the subject's identity accurately "
        f"while only adapting the pose, lighting, and background to match this scenario: {scenario}. "
        f"Do not alter the core facial structure."
    )
    
    # We use generate_content and pass STRICTLY text. No image parts allowed here.
    result = client.models.generate_content(
        model='gemini-2.5-flash-image',
        contents=strict_prompt,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(
                aspect_ratio="1:1"
            )
        )
    )
    
    # Save the output temporarily
    output_path = "daily_krushi.png"
    
    for part in result.parts:
        if part.inline_data:
            img = part.as_image() 
            img.save(output_path)
            break
            
    return output_path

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