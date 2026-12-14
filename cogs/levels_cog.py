"""Nebula Manager — Levels & XP Cog (Components V2)."""

from __future__ import annotations

import random
import time
from typing import Optional
import discord
from discord.ext import commands

from ui.cv2 import (
    NEBULA_ERROR,
    NEBULA_GOLD,
    NEBULA_INFO,
    NEBULA_PRIMARY,
    NEBULA_SUCCESS,
    NebulaPaginatedCV2View,
    send_cv2,
)
from utils.nebula_db import get_db


def xp_for_level(level: int) -> int:
    return 100 + (level * level * 45)


class LevelsCog(commands.Cog, name="Levels"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = get_db()

    def _get_user(self, guild_id: int, user_id: int) -> dict:
        row = self.db.execute(
            "SELECT * FROM levels_users WHERE guild_id=? AND user_id=?",
            (guild_id, user_id),
        ).fetchone()
        if row is None:
            self.db.execute(
                "INSERT INTO levels_users (guild_id, user_id) VALUES (?, ?)",
                (guild_id, user_id),
            )
            self.db.commit()
            row = self.db.execute(
                "SELECT * FROM levels_users WHERE guild_id=? AND user_id=?",
                (guild_id, user_id),
            ).fetchone()
        return dict(row)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or message.guild is None:
            return
        now = time.time()
        u = self._get_user(message.guild.id, message.author.id)
        if now - u["last_xp_at"] < 20:
            self.db.execute(
                "UPDATE levels_users SET messages=messages+1 WHERE guild_id=? AND user_id=?",
                (message.guild.id, message.author.id),
            )
            self.db.commit()
            return
        gain = random.randint(15, 30)
        xp = u["xp"] + gain
        lvl = u["level"]
        leveled = False
        while xp >= xp_for_level(lvl):
            xp -= xp_for_level(lvl)
            lvl += 1
            leveled = True
        self.db.execute(
            "UPDATE levels_users SET xp=?, level=?, messages=messages+1, last_xp_at=? WHERE guild_id=? AND user_id=?",
            (xp, lvl, now, message.guild.id, message.author.id),
        )
        self.db.commit()
        if leveled:
            try:
                await send_cv2(
                    message.channel,
                    title="🎉 Level Up!",
                    description=f"Congratulations {message.author.mention}! You reached **Level {lvl}**!",
                    color=NEBULA_GOLD,
                    thumbnail_url=message.author.display_avatar.url,
                )
            except Exception:
                pass

    @commands.hybrid_command(name="rank", aliases=["level", "xp"], description="View your or a member's server rank & XP.")
    @commands.guild_only()
    async def rank(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        u = self._get_user(ctx.guild.id, target.id)
        needed = xp_for_level(u["level"])
        pct = min(100, int((u["xp"] / max(1, needed)) * 100))
        filled = pct // 10
        bar = "🟪" * filled + "⬛" * (10 - filled)
        rank_row = self.db.execute(
            "SELECT COUNT(*)+1 AS rk FROM levels_users WHERE guild_id=? AND (level > ? OR (level = ? AND xp > ?))",
            (ctx.guild.id, u["level"], u["level"], u["xp"]),
        ).fetchone()
        rk = rank_row["rk"] if rank_row else 1
        await send_cv2(
            ctx,
            title=f"📊 {target.display_name}'s Rank",
            description=f"{bar} **{pct}%**",
            fields=[
                ("🏅 Server Rank", f"`#{rk}`"),
                ("⭐ Level", f"`{u['level']}`"),
                ("✨ XP", f"`{u['xp']:,} / {needed:,}`"),
                ("💬 Messages", f"`{u['messages']:,}`"),
            ],
            color=NEBULA_PRIMARY,
            thumbnail_url=target.display_avatar.url,
        )

    @commands.hybrid_command(name="leaderboard", aliases=["lb", "levels"], description="View the server XP leaderboard.")
    @commands.guild_only()
    async def leaderboard(self, ctx: commands.Context):
        rows = self.db.execute(
            "SELECT * FROM levels_users WHERE guild_id=? ORDER BY level DESC, xp DESC LIMIT 50",
            (ctx.guild.id,),
        ).fetchall()
        if not rows:
            return await send_cv2(ctx, title="🏆 XP Leaderboard", description="No XP recorded yet!", color=NEBULA_INFO)
        pages = []
        for i in range(0, len(rows), 10):
            lines = []
            for idx, r in enumerate(rows[i : i + 10], start=i + 1):
                medal = "🥇" if idx == 1 else "🥈" if idx == 2 else "🥉" if idx == 3 else f"`#{idx}`"
                lines.append(f"{medal} <@{r['user_id']}> — **Level {r['level']}** (`{r['xp']:,} XP` • {r['messages']:,} msgs)")
            pages.append(("🏆 XP Leaderboard", "\n".join(lines)))
        view = NebulaPaginatedCV2View(ctx.author.id, pages, color=NEBULA_GOLD, thumbnail_url=ctx.guild.icon.url if ctx.guild.icon else None)
        await send_cv2(ctx, view=view)

    @commands.hybrid_command(name="setxp", description="Admin: Set a member's level and XP.")
    @commands.has_permissions(administrator=True)
    @commands.guild_only()
    async def setxp(self, ctx: commands.Context, member: discord.Member, level: int, xp: int = 0):
        self._get_user(ctx.guild.id, member.id)
        self.db.execute(
            "UPDATE levels_users SET level=?, xp=? WHERE guild_id=? AND user_id=?",
            (max(0, level), max(0, xp), ctx.guild.id, member.id),
        )
        self.db.commit()
        await send_cv2(ctx, title="⚙️ XP Updated", description=f"Set {member.mention} to **Level {max(0, level)}** (`{max(0, xp)} XP`).", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="resetlevels", description="Admin: Reset all XP and levels in this server.")
    @commands.has_permissions(administrator=True)
    @commands.guild_only()
    async def resetlevels(self, ctx: commands.Context):
        self.db.execute("DELETE FROM levels_users WHERE guild_id=?", (ctx.guild.id,))
        self.db.commit()
        await send_cv2(ctx, title="🗑️ Levels Reset", description="All server XP and levels have been cleared.", color=NEBULA_ERROR)


async def setup(bot: commands.Bot):
    await bot.add_cog(LevelsCog(bot))
