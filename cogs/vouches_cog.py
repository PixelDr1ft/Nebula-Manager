"""Nebula Manager — Vouches Cog (Components V2)."""

from __future__ import annotations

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


class VouchesCog(commands.Cog, name="Vouches"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = get_db()

    @commands.hybrid_command(name="setvouchchannel", description="Set the channel where vouches are logged.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setvouchchannel(self, ctx: commands.Context, channel: discord.TextChannel):
        self.db.execute(
            "INSERT INTO vouch_settings (guild_id, channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id",
            (ctx.guild.id, channel.id),
        )
        self.db.commit()
        await send_cv2(ctx, title="✅ Vouch Channel Set", description=f"Vouches will now be logged in {channel.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="vouch", description="Leave a verified vouch for a member or seller.")
    @commands.guild_only()
    async def vouch(self, ctx: commands.Context, member: discord.Member, rating: int = 5, *, comment: str = "Fast & legit!"):
        if member.id == ctx.author.id or member.bot:
            return await send_cv2(ctx, title="Invalid Vouch", description="You cannot vouch for yourself or a bot.", color=NEBULA_ERROR)
        rating = max(1, min(5, rating))
        cur = self.db.execute(
            "INSERT INTO vouches (guild_id, author_id, target_id, rating, comment, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (ctx.guild.id, ctx.author.id, member.id, rating, comment[:500], time.time()),
        )
        self.db.commit()
        vouch_id = cur.lastrowid
        stars = "⭐" * rating
        await send_cv2(
            ctx,
            title=f"✅ Vouch #{vouch_id} Recorded",
            description=f"{ctx.author.mention} vouched for {member.mention}!",
            fields=[
                ("Rating", f"{stars} (`{rating}/5`)"),
                ("Comment", comment[:500]),
            ],
            color=NEBULA_GOLD,
            thumbnail_url=member.display_avatar.url,
        )
        row = self.db.execute("SELECT channel_id FROM vouch_settings WHERE guild_id=?", (ctx.guild.id,)).fetchone()
        if row and row["channel_id"] and row["channel_id"] != ctx.channel.id:
            ch = ctx.guild.get_channel(row["channel_id"])
            if ch:
                try:
                    await send_cv2(
                        ch,
                        title=f"⭐ New Vouch #{vouch_id}",
                        description=f"**Seller:** {member.mention}\n**Buyer:** {ctx.author.mention}\n**Rating:** {stars}\n**Comment:** {comment[:500]}",
                        color=NEBULA_GOLD,
                    )
                except Exception:
                    pass

    @commands.hybrid_command(name="vouches", aliases=["viewvouches"], description="View vouches received by a member.")
    @commands.guild_only()
    async def vouches(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        rows = self.db.execute(
            "SELECT * FROM vouches WHERE guild_id=? AND target_id=? ORDER BY id DESC LIMIT 40",
            (ctx.guild.id, target.id),
        ).fetchall()
        if not rows:
            return await send_cv2(ctx, title=f"⭐ {target.display_name}'s Vouches", description="No vouches found yet.", color=NEBULA_INFO)
        avg = sum(r["rating"] for r in rows) / len(rows)
        pages = []
        for i in range(0, len(rows), 8):
            lines = [f"`#{r['id']}` {'⭐'*r['rating']} by <@{r['author_id']}>: {r['comment']}" for r in rows[i : i + 8]]
            pages.append((f"⭐ {target.display_name} ({len(rows)} vouches • {avg:.1f}/5)", "\n".join(lines)))
        view = NebulaPaginatedCV2View(ctx.author.id, pages, color=NEBULA_GOLD, thumbnail_url=target.display_avatar.url)
        await send_cv2(ctx, view=view)

    @commands.hybrid_command(name="vouchleaderboard", aliases=["vouchlb"], description="Top vouched members in the server.")
    @commands.guild_only()
    async def vouchleaderboard(self, ctx: commands.Context):
        rows = self.db.execute(
            "SELECT target_id, COUNT(*) AS cnt, AVG(rating) AS avg_r FROM vouches WHERE guild_id=? GROUP BY target_id ORDER BY cnt DESC LIMIT 20",
            (ctx.guild.id,),
        ).fetchall()
        if not rows:
            return await send_cv2(ctx, title="🏆 Vouch Leaderboard", description="No vouches recorded yet.", color=NEBULA_INFO)
        lines = [f"`#{i}` <@{r['target_id']}> — **{r['cnt']}** vouches (`{r['avg_r']:.1f}⭐`)" for i, r in enumerate(rows, 1)]
        await send_cv2(ctx, title="🏆 Vouch Leaderboard", description="\n".join(lines), color=NEBULA_GOLD)

    @commands.hybrid_command(name="vouchinfo", description="Inspect details of a specific vouch by ID.")
    @commands.guild_only()
    async def vouchinfo(self, ctx: commands.Context, vouch_id: int):
        r = self.db.execute("SELECT * FROM vouches WHERE guild_id=? AND id=?", (ctx.guild.id, vouch_id)).fetchone()
        if not r:
            return await send_cv2(ctx, title="Not Found", description=f"Vouch `#{vouch_id}` does not exist.", color=NEBULA_ERROR)
        await send_cv2(
            ctx,
            title=f"🔎 Vouch #{r['id']}",
            fields=[
                ("Seller", f"<@{r['target_id']}>"),
                ("Author", f"<@{r['author_id']}>"),
                ("Rating", f"{'⭐'*r['rating']} (`{r['rating']}/5`)"),
                ("Comment", r["comment"]),
            ],
            color=NEBULA_PRIMARY,
        )

    @commands.hybrid_command(name="delvouch", description="Admin: Delete a vouch by ID.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def delvouch(self, ctx: commands.Context, vouch_id: int):
        cur = self.db.execute("DELETE FROM vouches WHERE guild_id=? AND id=?", (ctx.guild.id, vouch_id))
        self.db.commit()
        if cur.rowcount == 0:
            return await send_cv2(ctx, title="Not Found", description=f"Vouch `#{vouch_id}` not found.", color=NEBULA_ERROR)
        await send_cv2(ctx, title="🗑️ Vouch Deleted", description=f"Removed vouch `#{vouch_id}`.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="vouchstats", description="View server-wide vouch statistics.")
    @commands.guild_only()
    async def vouchstats(self, ctx: commands.Context):
        r = self.db.execute("SELECT COUNT(*) AS total, AVG(rating) AS avg_r FROM vouches WHERE guild_id=?", (ctx.guild.id,)).fetchone()
        total = r["total"] if r else 0
        avg = r["avg_r"] or 0.0
        await send_cv2(
            ctx,
            title="📈 Vouch Statistics",
            fields=[
                ("Total Vouches", f"`{total:,}`"),
                ("Average Rating", f"`{avg:.2f} / 5.00` ⭐"),
            ],
            color=NEBULA_INFO,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(VouchesCog(bot))
