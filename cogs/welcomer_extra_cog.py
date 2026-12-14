"""Nebula Manager — Welcomer Pro Cog (Components V2)."""

from __future__ import annotations

from typing import Optional
import discord
from discord.ext import commands

from ui.cv2 import NEBULA_ERROR, NEBULA_GOLD, NEBULA_INFO, NEBULA_PRIMARY, NEBULA_SUCCESS, send_cv2
from utils.nebula_db import get_db


class WelcomerExtraCog(commands.Cog, name="Welcomer"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = get_db()

    def _ensure(self, guild_id: int) -> dict:
        row = self.db.execute("SELECT * FROM welcomer_config WHERE guild_id=?", (guild_id,)).fetchone()
        if row is None:
            self.db.execute("INSERT INTO welcomer_config (guild_id) VALUES (?)", (guild_id,))
            self.db.commit()
            row = self.db.execute("SELECT * FROM welcomer_config WHERE guild_id=?", (guild_id,)).fetchone()
        return dict(row)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        cfg = self._ensure(member.guild.id)
        if cfg["autorole_id"]:
            role = member.guild.get_role(cfg["autorole_id"])
            if role:
                try:
                    await member.add_roles(role, reason="Nebula Welcomer AutoRole")
                except Exception:
                    pass
        if cfg["welcome_ch"]:
            ch = member.guild.get_channel(cfg["welcome_ch"])
            if ch:
                msg = cfg["welcome_msg"].replace("{user}", member.mention).replace("{server}", member.guild.name)
                try:
                    await send_cv2(
                        ch,
                        title=f"👋 Welcome to {member.guild.name}!",
                        description=f"{msg}\n\nMember `#{member.guild.member_count}`",
                        color=NEBULA_PRIMARY,
                        thumbnail_url=member.display_avatar.url,
                    )
                except Exception:
                    pass

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        cfg = self._ensure(member.guild.id)
        if cfg["leave_ch"]:
            ch = member.guild.get_channel(cfg["leave_ch"])
            if ch:
                msg = cfg["leave_msg"].replace("{user}", str(member)).replace("{server}", member.guild.name)
                try:
                    await send_cv2(ch, title="👋 Member Left", description=msg, color=NEBULA_INFO)
                except Exception:
                    pass

    @commands.hybrid_command(name="setwelcome", description="Set the welcome channel.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setwelcome(self, ctx: commands.Context, channel: discord.TextChannel):
        self._ensure(ctx.guild.id)
        self.db.execute("UPDATE welcomer_config SET welcome_ch=? WHERE guild_id=?", (channel.id, ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="✅ Welcome Channel Set", description=f"Welcomes will post in {channel.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setleave", description="Set the member leave log channel.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setleave(self, ctx: commands.Context, channel: discord.TextChannel):
        self._ensure(ctx.guild.id)
        self.db.execute("UPDATE welcomer_config SET leave_ch=? WHERE guild_id=?", (channel.id, ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="✅ Leave Channel Set", description=f"Leaves will post in {channel.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setautorole", description="Set the role automatically given to new members.")
    @commands.has_permissions(manage_roles=True)
    @commands.guild_only()
    async def setautorole(self, ctx: commands.Context, role: discord.Role):
        self._ensure(ctx.guild.id)
        self.db.execute("UPDATE welcomer_config SET autorole_id=? WHERE guild_id=?", (role.id, ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="✅ Auto-Role Set", description=f"New members will receive {role.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setwelcomemsg", description="Customize the welcome message ({user}, {server}).")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setwelcomemsg(self, ctx: commands.Context, *, message: str):
        self._ensure(ctx.guild.id)
        self.db.execute("UPDATE welcomer_config SET welcome_msg=? WHERE guild_id=?", (message[:1000], ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="✅ Welcome Message Updated", description=message[:1000], color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="welcometest", description="Preview the current welcome card.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def welcometest(self, ctx: commands.Context):
        cfg = self._ensure(ctx.guild.id)
        msg = cfg["welcome_msg"].replace("{user}", ctx.author.mention).replace("{server}", ctx.guild.name)
        await send_cv2(
            ctx,
            title=f"👋 Welcome to {ctx.guild.name}!",
            description=f"{msg}\n\nMember `#{ctx.guild.member_count}`",
            color=NEBULA_GOLD,
            thumbnail_url=ctx.author.display_avatar.url,
            footer="Welcome Preview",
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(WelcomerExtraCog(bot))
