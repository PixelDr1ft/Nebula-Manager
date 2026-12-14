"""Nebula Manager — AI Shop & Stock Manager Cog (Components V2)."""

from __future__ import annotations

import json
import discord
from discord.ext import commands

from ui.cv2 import NEBULA_ERROR, NEBULA_INFO, NEBULA_PRIMARY, NEBULA_SUCCESS, send_cv2
from utils.nebula_db import get_db


class AIShopCog(commands.Cog, name="AI Shop"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = get_db()

    def _ensure_cfg(self, guild_id: int) -> dict:
        row = self.db.execute("SELECT * FROM ai_shop_config WHERE guild_id=?", (guild_id,)).fetchone()
        if row is None:
            self.db.execute("INSERT INTO ai_shop_config (guild_id) VALUES (?)", (guild_id,))
            self.db.commit()
            row = self.db.execute("SELECT * FROM ai_shop_config WHERE guild_id=?", (guild_id,)).fetchone()
        return dict(row)

    @commands.hybrid_command(name="airestock", description="Admin: Add stock lines for a product.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def airestock(self, ctx: commands.Context, product: str, *, lines: str):
        new_lines = [ln.strip() for ln in lines.splitlines() if ln.strip()]
        row = self.db.execute("SELECT stock_json FROM ai_shop_stock WHERE guild_id=? AND product=?", (ctx.guild.id, product)).fetchone()
        existing = json.loads(row["stock_json"]) if row else []
        existing.extend(new_lines)
        self.db.execute(
            "INSERT INTO ai_shop_stock (guild_id, product, stock_json) VALUES (?, ?, ?) ON CONFLICT(guild_id, product) DO UPDATE SET stock_json=excluded.stock_json",
            (ctx.guild.id, product, json.dumps(existing)),
        )
        self.db.commit()
        await send_cv2(ctx, title="📦 Stock Added", description=f"Added `{len(new_lines)}` items to **{product}** (Total: `{len(existing)}`).", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="stock", description="View available digital stock counts.")
    @commands.guild_only()
    async def stock(self, ctx: commands.Context):
        rows = self.db.execute("SELECT product, stock_json FROM ai_shop_stock WHERE guild_id=?", (ctx.guild.id,)).fetchall()
        if not rows:
            return await send_cv2(ctx, title="📦 Digital Stock", description="No stock items configured yet.", color=NEBULA_INFO)
        lines = [f"• **{r['product']}** — `{len(json.loads(r['stock_json']))}` in stock" for r in rows]
        await send_cv2(ctx, title="📦 Live Digital Stock", description="\n".join(lines), color=NEBULA_PRIMARY)

    @commands.hybrid_command(name="clearstock", description="Admin: Clear stock for a product.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def clearstock(self, ctx: commands.Context, product: str):
        self.db.execute("DELETE FROM ai_shop_stock WHERE guild_id=? AND lower(product)=lower(?)", (ctx.guild.id, product))
        self.db.commit()
        await send_cv2(ctx, title="🗑️ Stock Cleared", description=f"Cleared stock for **{product}**.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="aimanager", description="Toggle the AI Shop Manager.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def aimanager(self, ctx: commands.Context, enabled: bool):
        self._ensure_cfg(ctx.guild.id)
        self.db.execute("UPDATE ai_shop_config SET enabled=? WHERE guild_id=?", (1 if enabled else 0, ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="🤖 AI Manager", description=f"AI Manager is now **{'ENABLED' if enabled else 'DISABLED'}**.", color=NEBULA_SUCCESS if enabled else NEBULA_ERROR)

    @commands.hybrid_command(name="aisettings", description="View AI Shop Manager settings.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def aisettings(self, ctx: commands.Context):
        cfg = self._ensure_cfg(ctx.guild.id)
        await send_cv2(
            ctx,
            title="🤖 AI Manager Settings",
            fields=[
                ("Status", "✅ Enabled" if cfg["enabled"] else "❌ Disabled"),
                ("System Prompt", cfg["prompt"][:500]),
            ],
            color=NEBULA_INFO,
        )

    @commands.hybrid_command(name="aisetprompt", description="Admin: Customize the AI Shop Manager system prompt.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def aisetprompt(self, ctx: commands.Context, *, prompt: str):
        self._ensure_cfg(ctx.guild.id)
        self.db.execute("UPDATE ai_shop_config SET prompt=? WHERE guild_id=?", (prompt[:1000], ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="✅ Prompt Updated", description="AI Shop Manager prompt updated.", color=NEBULA_SUCCESS)


async def setup(bot: commands.Bot):
    await bot.add_cog(AIShopCog(bot))
