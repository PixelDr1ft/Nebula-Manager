"""Nebula Manager — Trades & Mercy Cog (Components V2)."""

from __future__ import annotations

import time
import discord
from discord.ext import commands

from ui.cv2 import NEBULA_GOLD, NEBULA_INFO, NEBULA_PRIMARY, NEBULA_SUCCESS, send_cv2
from utils.nebula_db import get_db


class TradesCog(commands.Cog, name="Trades"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = get_db()

    @commands.hybrid_command(name="settradechannel", description="Set the server trade log channel.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def settradechannel(self, ctx: commands.Context, channel: discord.TextChannel):
        self.db.execute(
            "INSERT INTO trade_settings (guild_id, channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id",
            (ctx.guild.id, channel.id),
        )
        self.db.commit()
        await send_cv2(ctx, title="✅ Trade Channel Set", description=f"Trades will be logged in {channel.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="trade", description="Log a completed trade between two members.")
    @commands.guild_only()
    async def trade(self, ctx: commands.Context, partner: discord.Member, *, details: str):
        cur = self.db.execute(
            "INSERT INTO trade_logs (guild_id, user1_id, user2_id, details, created_at) VALUES (?, ?, ?, ?, ?)",
            (ctx.guild.id, ctx.author.id, partner.id, details[:500], time.time()),
        )
        self.db.commit()
        tid = cur.lastrowid
        await send_cv2(
            ctx,
            title=f"🤝 Trade #{tid} Logged",
            fields=[
                ("Trader 1", ctx.author.mention),
                ("Trader 2", partner.mention),
                ("Details", details[:500]),
            ],
            color=NEBULA_PRIMARY,
        )

    @commands.hybrid_command(name="mercy", description="Increment and display the server mercy/middleman counter.")
    @commands.guild_only()
    async def mercy(self, ctx: commands.Context):
        self.db.execute(
            "INSERT INTO trade_settings (guild_id, mercy_count) VALUES (?, 1) ON CONFLICT(guild_id) DO UPDATE SET mercy_count=mercy_count+1",
            (ctx.guild.id,),
        )
        self.db.commit()
        row = self.db.execute("SELECT mercy_count FROM trade_settings WHERE guild_id=?", (ctx.guild.id,)).fetchone()
        cnt = row["mercy_count"] if row else 1
        await send_cv2(ctx, title="🕊️ Mercy Counter", description=f"Total recorded mercies/deals: **`{cnt:,}`**", color=NEBULA_GOLD)

    @commands.hybrid_command(name="tradeinfo", description="Show server trade & mercy statistics.")
    @commands.guild_only()
    async def tradeinfo(self, ctx: commands.Context):
        t = self.db.execute("SELECT COUNT(*) AS cnt FROM trade_logs WHERE guild_id=?", (ctx.guild.id,)).fetchone()
        s = self.db.execute("SELECT * FROM trade_settings WHERE guild_id=?", (ctx.guild.id,)).fetchone()
        ch = f"<#{s['channel_id']}>" if s and s["channel_id"] else "Not configured"
        mercy = s["mercy_count"] if s else 0
        await send_cv2(
            ctx,
            title="📊 Trade Overview",
            fields=[
                ("Logged Trades", f"`{t['cnt'] if t else 0:,}`"),
                ("Mercy Count", f"`{mercy:,}`"),
                ("Log Channel", ch),
            ],
            color=NEBULA_INFO,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(TradesCog(bot))
