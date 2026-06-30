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

def generate_krushi_image(scenario, face_reference_path, pose_reference_path):
    """Generate the image using the multimodal content generation pipeline."""
    
    # We load both reference images as Parts
    image_parts = []
    for path in [face_reference_path, pose_reference_path]:
        with open(path, "rb") as f:
            image_parts.append(
                types.Part.from_bytes(
                    data=f.read(),
                    mime_type="image/png"
                )
            )

    strict_prompt = (
        f"Enable strict facial and identity consistency mode. Prioritize the facial features "
        f"and subject identity from the provided reference images for this generation. "
        f"Maintain the subject's unique identity accurately while only adapting the pose, "
        f"lighting, attire, and background to match this scenario: {scenario}. "
        f"Do not alter the core identity or facial structure."
    )
    
    # ─── THE REAL FIX ───
    # We use generate_content and pass both the prompt and the images together.
    contents = [strict_prompt] + image_parts
    
    # We force the model to return an image instead of text
    result = client.models.generate_content(
        model='gemini-2.5-flash-image',
        contents=contents,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(
                aspect_ratio="1:1"
            )
        )
    )
    
    # Save the output temporarily
    output_path = "daily_krushi.png"
    
    # Extract the image from the multimodal response parts
    for part in result.parts:
        if part.inline_data:
            # .as_image() returns a PIL Image object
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
def main():
    print(f"Booting Krushi Visual Core — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Pick today's vibe
    todays_scenario = random.choice(SCENARIOS)
    print(f"Selected scenario: {todays_scenario}")
    
    # Your downloaded and renamed reference images
    face_anchor = "krushi_face.png"
    pose_anchor = "krushi_pose_sheet.png"
    
    caption = generate_selfie_caption(todays_scenario)
    output_img = generate_krushi_image(todays_scenario, face_anchor, pose_anchor)
    
    send_to_discord(output_img, caption)
    
    # Clean up the evidence
    if os.path.exists(output_img):
        os.remove(output_img)

if __name__ == "__main__":
    main()