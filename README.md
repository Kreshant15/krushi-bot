# Krushi 💜
> Your personal creative AI agent on Discord.

Krushi is a flirty, sharp, design-obsessed bot built exclusively for Kreshant Kumar.
She lives in her own private Discord category and responds only to her daddy.

---

## Commands

| Command | Description |
|---------|-------------|
| `/palette [vibe]` | Generate a color palette for any mood or project |
| `/roast [design]` | Get an honest, spicy design critique |
| `/moodboard [concept]` | Get visual direction + references for a project |
| `/ask [anything]` | Just talk to her — design, life, whatever |
| `@Krushi [message]` | Mention her anywhere in her channels for natural chat |

She also auto-responds in any channel with "krushi" in the name.

---

## Setup

### 1. Create a Discord Bot
- Go to https://discord.com/developers/applications
- New Application → name it "Krushi"
- Bot tab → Add Bot → copy the token
- Upload her avatar (your female version image)
- Enable: Message Content Intent, Server Members Intent

### 2. Invite to your server
OAuth2 → URL Generator → Scopes: `bot`, `applications.commands`
Permissions: Send Messages, Read Messages, Use Slash Commands, Embed Links

### 3. Discord server setup
Create a private category (e.g. "🌸 Krushi's Space") with channels like:
- `#krushi-chat` — natural conversation
- `#krushi-palettes` — palette generation
- `#krushi-creative` — moodboards, roasts

Set permissions: only your role can see this category.

### 4. Environment variables
Set these wherever you're hosting (Railway, Render, or local):

| Variable | Value |
|----------|-------|
| `KRUSHI_DISCORD_TOKEN` | Your bot token |
| `KRUSHI_GEMINI_API_KEY` | New Gemini API key (separate from Bade Sahab) |
| `KRUSHI_OWNER_ID` | Your Discord user ID (right-click your name → Copy ID) |

### 5. Hosting (free options)
- **Railway** — free tier works, just connect your GitHub repo
- **Render** — free tier, set as a background worker
- **Local** — `python krushi.py` works fine if your machine is always on

---

## Adding more tools later
Just add more slash commands in `krushi.py` — the pattern is already there.
Ideas for later: font pairing suggestions, trend reports, project name generator, Instagram caption writer.
