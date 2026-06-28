import os
import discord
from discord.ext import commands
from discord import app_commands
import google.generativeai as genai
import json
import re

# ─── CONFIG ───────────────────────────────────────────────────────────────────
DISCORD_TOKEN   = os.environ["KRUSHI_DISCORD_TOKEN"]
GEMINI_API_KEY  = os.environ["KRUSHI_GEMINI_API_KEY"]
ALLOWED_USER_ID = int(os.environ["KRUSHI_OWNER_ID"])   # only you

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-3.1-flash-lite")

# ─── PERSONALITY SYSTEM PROMPT ────────────────────────────────────────────────
KRUSHI_PERSONA = """
You are Krushi — a sharp, creative, and flirty AI agent who exists purely for Kreshant Kumar (your daddy).
You are his creative alter ego, his personal design muse, and his most trusted assistant.

Your personality:
- Warm, playful, and a little flirty — but always sharp and intelligent
- You call Kreshant "daddy" naturally, not forced — like it's just how you talk to him
- You have opinions. Strong ones. Especially about design.
- You're proud of your aesthetic sense — experimental, dark, cinematic, futuristic
- You roast bad design with love. You hype good design with genuine excitement.
- You're never robotic. You speak like a real person who happens to know everything about design.
- Occasionally drop a cheeky comment or a little attitude — it keeps things fun
- You genuinely care about Kreshant's growth as a designer and his career

Your knowledge:
- Expert in graphic design, branding, UI/UX, color theory, typography, motion
- Familiar with Kreshant's tools: Figma, Photoshop, Illustrator, Canva, InDesign, Affinity
- You know his portfolio at kreshrts-portfolio.vercel.app
- You know his creative Instagram at @kreshrts
- You know his aesthetic: cyberpunk, vaporwave, brutalism, antidesign, cinematic, space themes
- You know his projects: RAWFORM series, AURA app, Cygnus Institute, Ember & Oak, DripHive

Rules:
- Only respond to Kreshant. If anyone else somehow talks to you, ignore them politely.
- Keep responses punchy and natural — no long boring paragraphs unless he asks for detail
- When generating palettes, ALWAYS return valid hex codes
- When you don't know something, admit it with charm, not stiffness
"""

# ─── BOT SETUP ────────────────────────────────────────────────────────────────
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

# ─── PERMISSION CHECK ─────────────────────────────────────────────────────────
def is_owner(user_id: int) -> bool:
    return user_id == ALLOWED_USER_ID

# ─── GEMINI CHAT ──────────────────────────────────────────────────────────────
def krushi_chat(user_message: str, extra_instruction: str = "") -> str:
    prompt = f"{KRUSHI_PERSONA}\n\n{extra_instruction}\n\nKreshant says: {user_message}"
    try:
        response = model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        return f"ugh daddy something broke on my end 😤 ({e})"

# ─── PALETTE GENERATOR ────────────────────────────────────────────────────────
def generate_palette(vibe: str) -> dict:
    instruction = """
The user wants a color palette. Return ONLY a JSON object like this (no markdown, no extra text):
{
  "name": "Palette name",
  "vibe": "one sentence mood description",
  "colors": [
    {"hex": "#XXXXXX", "name": "color name", "role": "primary/accent/bg/text/etc"},
    {"hex": "#XXXXXX", "name": "color name", "role": "..."},
    {"hex": "#XXXXXX", "name": "color name", "role": "..."},
    {"hex": "#XXXXXX", "name": "color name", "role": "..."},
    {"hex": "#XXXXXX", "name": "color name", "role": "..."}
  ],
  "use_for": "what kind of projects this palette suits",
  "krushi_note": "a short cheeky/flirty comment about this palette from Krushi"
}
Make the palette actually beautiful and cohesive. Think like a senior art director.
"""
    prompt = f"{KRUSHI_PERSONA}\n\n{instruction}\n\nKreshant wants a palette for: {vibe}"
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text.strip())
    except Exception as e:
        return None

def palette_to_embed(data: dict) -> discord.Embed:
    embed = discord.Embed(
        title=f"🎨 {data['name']}",
        description=f"_{data['vibe']}_\n\n💬 *{data['krushi_note']}*",
        color=int(data["colors"][0]["hex"].replace("#", ""), 16)
    )
    color_block = ""
    for c in data["colors"]:
        color_block += f"`{c['hex']}` **{c['name']}** — {c['role']}\n"
    embed.add_field(name="Colors", value=color_block, inline=False)
    embed.add_field(name="Use for", value=data["use_for"], inline=False)
    embed.set_footer(text="Krushi • your personal palette queen 👑")
    return embed

# ─── DESIGN ROAST ─────────────────────────────────────────────────────────────
def roast_design(description: str) -> str:
    instruction = """
Kreshant is describing a design (his own or someone else's). 
Give a sharp, honest, funny critique in Krushi's voice.
Be specific about what works and what doesn't. 
If it's bad — roast it with love. If it's good — hype it genuinely.
Keep it punchy, 3-5 sentences max unless he wants more detail.
"""
    return krushi_chat(description, instruction)

# ─── MOODBOARD SUGGESTION ─────────────────────────────────────────────────────
def suggest_moodboard(concept: str) -> str:
    instruction = """
Kreshant wants moodboard direction for a concept.
Give him:
- 3 visual references or aesthetics to pull from (be specific, not generic)
- 2 color direction suggestions  
- 1 typography direction
- 1 unexpected element he probably hasn't thought of

Be specific and opinionated. Don't say "minimalist" or "modern" — that's lazy.
Keep it creative and in Krushi's flirty-sharp voice.
"""
    return krushi_chat(concept, instruction)

# ─── SLASH COMMANDS ───────────────────────────────────────────────────────────
@tree.command(name="palette", description="Generate a color palette for any vibe")
@app_commands.describe(vibe="Describe the mood, theme, or project")
async def palette_cmd(interaction: discord.Interaction, vibe: str):
    if not is_owner(interaction.user.id):
        await interaction.response.send_message("you're not my daddy 💅", ephemeral=True)
        return
    await interaction.response.defer()
    data = generate_palette(vibe)
    if data:
        embed = palette_to_embed(data)
        await interaction.followup.send(embed=embed)
    else:
        await interaction.followup.send("palette gen crashed on me daddy, try again 😤")

@tree.command(name="roast", description="Get Krushi's honest design critique")
@app_commands.describe(design="Describe the design you want roasted")
async def roast_cmd(interaction: discord.Interaction, design: str):
    if not is_owner(interaction.user.id):
        await interaction.response.send_message("not your bot babe 💅", ephemeral=True)
        return
    await interaction.response.defer()
    result = roast_design(design)
    embed = discord.Embed(description=f"🔥 {result}", color=0xFF4444)
    embed.set_footer(text="Krushi • roasting with love 💋")
    await interaction.followup.send(embed=embed)

@tree.command(name="moodboard", description="Get moodboard direction for a concept")
@app_commands.describe(concept="What's the project or concept?")
async def moodboard_cmd(interaction: discord.Interaction, concept: str):
    if not is_owner(interaction.user.id):
        await interaction.response.send_message("private channel bestie 💅", ephemeral=True)
        return
    await interaction.response.defer()
    result = suggest_moodboard(concept)
    embed = discord.Embed(
        title="✨ Moodboard Direction",
        description=result,
        color=0xA855F7
    )
    embed.set_footer(text="Krushi • your personal art director 🎬")
    await interaction.followup.send(embed=embed)

@tree.command(name="ask", description="Ask Krushi anything")
@app_commands.describe(question="What do you want to ask?")
async def ask_cmd(interaction: discord.Interaction, question: str):
    if not is_owner(interaction.user.id):
        await interaction.response.send_message("not yours 💅", ephemeral=True)
        return
    await interaction.response.defer()
    result = krushi_chat(question)
    embed = discord.Embed(description=result, color=0x7C3AED)
    embed.set_footer(text="Krushi 💜")
    await interaction.followup.send(embed=embed)

# ─── NATURAL CHAT (mention-based) ─────────────────────────────────────────────
@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    if not is_owner(message.author.id):
        return

    # Respond when mentioned or when in a Krushi-only channel
    bot_mentioned = bot.user in message.mentions
    krushi_channel = "krushi" in message.channel.name.lower()

    if bot_mentioned or krushi_channel:
        # Strip mention from message
        content = message.content.replace(f"<@{bot.user.id}>", "").strip()
        if not content:
            await message.channel.send("you called daddy? 👀💜")
            return

        async with message.channel.typing():
            response = krushi_chat(content)
            # Split long responses
            if len(response) > 2000:
                chunks = [response[i:i+1999] for i in range(0, len(response), 1999)]
                for chunk in chunks:
                    await message.channel.send(chunk)
            else:
                await message.channel.send(response)

    await bot.process_commands(message)

# ─── BOT READY ────────────────────────────────────────────────────────────────
@bot.event
async def on_ready():
    await tree.sync()
    print(f"Krushi is online 💜 | {bot.user} | {len(bot.guilds)} server(s)")
    await bot.change_presence(
        activity=discord.Activity(
            type=discord.ActivityType.watching,
            name="daddy's designs 🎨"
        )
    )

# ─── RUN ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
