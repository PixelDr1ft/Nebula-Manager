# Nebula-Manager
Advanced Discord moderation, economy, shop, tickets, games & management bot powered by **Discord.py Components V2** (`ui.LayoutView`, `ui.Container`, `ui.Section`, `ui.TextDisplay`, `ui.Separator`, `ui.ActionRow`).

## Features
- **300+ Working Hybrid & Prefix Commands** across Moderation, Economy, Levels, Pro Shop, Vouches, Trades, Tickets, AutoMod, Welcomer, AI Shop, Fun & Interactive Games.
- **Components V2 UI Engine** (`ui/cv2.py`): Automatically upgrades command responses and paginated menus into sleek Components V2 container layouts with accent colors, thumbnails, separators, and interactive buttons (with graceful `discord.Embed` fallback on older `discord.py`).
- **Modular Cogs** (`cogs/`): Cleanly separated modules sharing `moderation.sqlite3` via `utils/nebula_db.py`.

## Setup
```bash
pip install -r requirements.txt
cp .env.example .env
# Add your DISCORD_TOKEN to .env
python bot.py
```
