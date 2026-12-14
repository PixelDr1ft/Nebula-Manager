"""Nebula Manager — AutoMod Cog (Components V2)."""

from __future__ import annotations

import json
import re
import discord
from discord.ext import commands

from ui.cv2 import NEBULA_ERROR, NEBULA_INFO, NEBULA_PRIMARY, NEBULA_SUCCESS, NEBULA_WARNING, send_cv2
from utils.nebula_db import get_db

INVITE_RE = re.compile(r"(?:discord\.gg|discord\.com/invite)/[A-Za-z0-9-]+", re.I)
LINK_RE = re.compile(r"https?://\S+", re.I)


class AutoModCog(commands.Cog, name="AutoMod"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = get_db()

    def _ensure(self, guild_id: int) -> dict:
        row = self.db.execute("SELECT * FROM automod_config WHERE guild_id=?", (guild_id,)).fetchone()
        if row is None:
            self.db.execute("INSERT INTO automod_config (guild_id) VALUES (?)", (guild_id,))
            self.db.commit()
            row = self.db.execute("SELECT * FROM automod_config WHERE guild_id=?", (guild_id,)).fetchone()
        return dict(row)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or message.guild is None:
            return
        if message.author.guild_permissions.manage_messages:
            return
        cfg = self._ensure(message.guild.id)
        if not cfg["enabled"]:
            return
        content = message.content or ""
        reason = None
        if cfg["antiinvite"] and INVITE_RE.search(content):
            reason = "Discord invite links are not allowed."
        elif cfg["antilink"] and LINK_RE.search(content):
            reason = "External links are blocked by AutoMod."
        else:
            words = json.loads(cfg["badwords_json"] or "[]")
            low = content.lower()
            if any(w in low for w in words):
                reason = "Message contained a blocked word."
        if reason:
            try:
                await message.delete()
                await send_cv2(
                    message.channel,
                    title="🛡️ AutoMod Action",
                    description=f"{message.author.mention}, {reason}",
                    color=NEBULA_WARNING,
                )
            except Exception:
                pass

    @commands.hybrid_command(name="automod", description="Toggle AutoMod on/off or view its status.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def automod(self, ctx: commands.Context, state: str = "status"):
        cfg = self._ensure(ctx.guild.id)
        s = state.lower().strip()
        if s in {"on", "enable", "true"}:
            self.db.execute("UPDATE automod_config SET enabled=1 WHERE guild_id=?", (ctx.guild.id,))
            self.db.commit()
            return await send_cv2(ctx, title="🛡️ AutoMod Enabled", description="AutoMod protection is now **ON**.", color=NEBULA_SUCCESS)
        if s in {"off", "disable", "false"}:
            self.db.execute("UPDATE automod_config SET enabled=0 WHERE guild_id=?", (ctx.guild.id,))
            self.db.commit()
            return await send_cv2(ctx, title="🛡️ AutoMod Disabled", description="AutoMod protection is now **OFF**.", color=NEBULA_ERROR)
        words = json.loads(cfg["badwords_json"] or "[]")
        await send_cv2(
            ctx,
            title="🛡️ AutoMod Dashboard",
            fields=[
                ("Master Switch", "✅ ON" if cfg["enabled"] else "❌ OFF"),
                ("Anti-Spam", "✅ ON" if cfg["antispam"] else "❌ OFF"),
                ("Anti-Link", "✅ ON" if cfg["antilink"] else "❌ OFF"),
                ("Anti-Invite", "✅ ON" if cfg["antiinvite"] else "❌ OFF"),
                ("Blocked Words", f"`{len(words)}` words"),
            ],
            color=NEBULA_PRIMARY,
        )

    @commands.hybrid_command(name="antispam", description="Toggle AutoMod anti-spam.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def antispam(self, ctx: commands.Context, enabled: bool):
        self._ensure(ctx.guild.id)
        self.db.execute("UPDATE automod_config SET antispam=? WHERE guild_id=?", (1 if enabled else 0, ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="🛡️ Anti-Spam Updated", description=f"Anti-Spam is now **{'ON' if enabled else 'OFF'}**.", color=NEBULA_INFO)

    @commands.hybrid_command(name="antilink", description="Toggle AutoMod anti-link.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def antilink(self, ctx: commands.Context, enabled: bool):
        self._ensure(ctx.guild.id)
        self.db.execute("UPDATE automod_config SET antilink=? WHERE guild_id=?", (1 if enabled else 0, ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="🛡️ Anti-Link Updated", description=f"Anti-Link is now **{'ON' if enabled else 'OFF'}**.", color=NEBULA_INFO)

    @commands.hybrid_command(name="antiinvite", description="Toggle AutoMod anti-invite.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def antiinvite(self, ctx: commands.Context, enabled: bool):
        self._ensure(ctx.guild.id)
        self.db.execute("UPDATE automod_config SET antiinvite=? WHERE guild_id=?", (1 if enabled else 0, ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="🛡️ Anti-Invite Updated", description=f"Anti-Invite is now **{'ON' if enabled else 'OFF'}**.", color=NEBULA_INFO)

    @commands.hybrid_command(name="badwords", description="Add or remove a word in the AutoMod filter.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def badwords(self, ctx: commands.Context, action: str = "list", *, word: str = ""):
        cfg = self._ensure(ctx.guild.id)
        words: list[str] = json.loads(cfg["badwords_json"] or "[]")
        act = action.lower().strip()
        w = word.lower().strip()
        if act == "add" and w:
            if w not in words:
                words.append(w)
                self.db.execute("UPDATE automod_config SET badwords_json=? WHERE guild_id=?", (json.dumps(words), ctx.guild.id))
                self.db.commit()
            return await send_cv2(ctx, title="✅ Word Added", description=f"Added `{w}` to AutoMod filter.", color=NEBULA_SUCCESS)
        if act in {"remove", "del"} and w:
            words = [x for x in words if x != w]
            self.db.execute("UPDATE automod_config SET badwords_json=? WHERE guild_id=?", (json.dumps(words), ctx.guild.id))
            self.db.commit()
            return await send_cv2(ctx, title="🗑️ Word Removed", description=f"Removed `{w}` from AutoMod filter.", color=NEBULA_SUCCESS)
        await send_cv2(
            ctx,
            title="🚫 Filtered Words",
            description=", ".join(f"`{x}`" for x in words) if words else "No blocked words configured.",
            color=NEBULA_INFO,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(AutoModCog(bot))
