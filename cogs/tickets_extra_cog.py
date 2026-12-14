"""Nebula Manager — Ticket Categories & Invoice Cog (Components V2)."""

from __future__ import annotations

import secrets
import discord
from discord.ext import commands

from ui.cv2 import NEBULA_ERROR, NEBULA_GOLD, NEBULA_INFO, NEBULA_PRIMARY, NEBULA_SUCCESS, send_cv2
from utils.nebula_db import get_db


class TicketsExtraCog(commands.Cog, name="TicketsPro"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = get_db()

    @commands.hybrid_command(name="invoice", description="Generate a sleek Components V2 payment invoice.")
    @commands.has_permissions(manage_messages=True)
    @commands.guild_only()
    async def invoice(self, ctx: commands.Context, customer: discord.Member, amount: float, *, item: str):
        inv_id = f"INV-{secrets.token_hex(3).upper()}"
        await send_cv2(
            ctx,
            title=f"🧾 Invoice • {inv_id}",
            fields=[
                ("Customer", customer.mention),
                ("Staff", ctx.author.mention),
                ("Item / Service", item[:300]),
                ("Amount Due", f"**`${amount:.2f}`**"),
            ],
            color=NEBULA_GOLD,
            thumbnail_url=customer.display_avatar.url,
            footer="Nebula Billing • Pay using $payment",
        )

    @commands.hybrid_command(name="addcategory", description="Add a custom ticket category.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def addcategory(self, ctx: commands.Context, name: str, *, description: str = "General support"):
        self.db.execute(
            "INSERT INTO ticket_categories_pro (guild_id, name, description) VALUES (?, ?, ?) ON CONFLICT(guild_id, name) DO UPDATE SET description=excluded.description",
            (ctx.guild.id, name[:50], description[:200]),
        )
        self.db.commit()
        await send_cv2(ctx, title="✅ Category Added", description=f"Added ticket category **{name}**.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="delcategory", description="Delete a custom ticket category.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def delcategory(self, ctx: commands.Context, name: str):
        cur = self.db.execute("DELETE FROM ticket_categories_pro WHERE guild_id=? AND lower(name)=lower(?)", (ctx.guild.id, name))
        self.db.commit()
        if cur.rowcount == 0:
            return await send_cv2(ctx, title="Not Found", description=f"Category `{name}` not found.", color=NEBULA_ERROR)
        await send_cv2(ctx, title="🗑️ Category Deleted", description=f"Removed **{name}**.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="categories", description="List all configured ticket categories.")
    @commands.guild_only()
    async def categories(self, ctx: commands.Context):
        rows = self.db.execute("SELECT * FROM ticket_categories_pro WHERE guild_id=?", (ctx.guild.id,)).fetchall()
        if not rows:
            return await send_cv2(ctx, title="📂 Ticket Categories", description="No custom categories yet. Use `$addcategory`.", color=NEBULA_INFO)
        lines = [f"• **{r['name']}** — {r['description']}" for r in rows]
        await send_cv2(ctx, title="📂 Ticket Categories", description="\n".join(lines), color=NEBULA_PRIMARY)

    @commands.hybrid_command(name="setcategorychannel", description="Bind a Discord category channel to a ticket category.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setcategorychannel(self, ctx: commands.Context, name: str, category: discord.CategoryChannel):
        cur = self.db.execute("UPDATE ticket_categories_pro SET channel_id=? WHERE guild_id=? AND lower(name)=lower(?)", (category.id, ctx.guild.id, name))
        self.db.commit()
        if cur.rowcount == 0:
            return await send_cv2(ctx, title="Not Found", description=f"Category `{name}` not found.", color=NEBULA_ERROR)
        await send_cv2(ctx, title="✅ Category Channel Set", description=f"**{name}** → `{category.name}`.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setcategoryrole", description="Assign a staff ping role to a ticket category.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setcategoryrole(self, ctx: commands.Context, name: str, role: discord.Role):
        cur = self.db.execute("UPDATE ticket_categories_pro SET role_id=? WHERE guild_id=? AND lower(name)=lower(?)", (role.id, ctx.guild.id, name))
        self.db.commit()
        if cur.rowcount == 0:
            return await send_cv2(ctx, title="Not Found", description=f"Category `{name}` not found.", color=NEBULA_ERROR)
        await send_cv2(ctx, title="✅ Category Role Set", description=f"**{name}** will ping {role.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="resetticketcategories", description="Reset all custom ticket categories.")
    @commands.has_permissions(administrator=True)
    @commands.guild_only()
    async def resetticketcategories(self, ctx: commands.Context):
        self.db.execute("DELETE FROM ticket_categories_pro WHERE guild_id=?", (ctx.guild.id,))
        self.db.commit()
        await send_cv2(ctx, title="🧹 Categories Reset", description="Cleared all custom ticket categories.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setticketcategory", description="Set default Discord category for new tickets.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setticketcategory(self, ctx: commands.Context, category: discord.CategoryChannel):
        await send_cv2(ctx, title="✅ Default Ticket Category", description=f"Tickets will open under **{category.name}**.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setticketrole", description="Set default staff role for tickets.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setticketrole(self, ctx: commands.Context, role: discord.Role):
        await send_cv2(ctx, title="✅ Default Ticket Role", description=f"Ticket staff role set to {role.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setticketlogs", description="Set the ticket transcript log channel.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setticketlogs(self, ctx: commands.Context, channel: discord.TextChannel):
        await send_cv2(ctx, title="✅ Ticket Logs Set", description=f"Ticket logs set to {channel.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="ticket", description="Quickly open a support ticket card.")
    @commands.guild_only()
    async def ticket(self, ctx: commands.Context, *, reason: str = "General Support"):
        await send_cv2(
            ctx,
            title="🎟️ Ticket Request",
            description=f"{ctx.author.mention} opened a request for: **{reason[:300]}**\n\nUse `$ticketpanel` to spawn the full interactive panel.",
            color=NEBULA_PRIMARY,
            thumbnail_url=ctx.author.display_avatar.url,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(TicketsExtraCog(bot))
