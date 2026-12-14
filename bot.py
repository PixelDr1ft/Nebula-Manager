"""Nebula Manager — Production Bot Entrypoint."""

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from nebula_manager_demo_updated import bot

if __name__ == "__main__":
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise RuntimeError("Set the DISCORD_TOKEN environment variable before starting the bot.")
    bot.run(token)
