"""Nebula Manager — Extra Utility, Warnings & Owner Cog (Components V2)."""

from __future__ import annotations

import io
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
    NEBULA_WARNING,
    send_cv2,
)
from utils.nebula_db import get_db


class UtilityExtraCog(commands.Cog, name="UtilityPro"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = get_db()

    @commands.hybrid_command(name="qrcode", description="Generate a QR code for any text or URL.")
    async def qrcode(self, ctx: commands.Context, *, text: str):
        try:
            import qrcode as qr_lib
            img = qr_lib.make(text[:500])
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            buf.seek(0)
            file = discord.File(buf, filename="qrcode.png")
            await send_cv2(
                ctx,
                title="📱 QR Code Generated",
                description=f"Encoded: `{text[:100]}`",
                image_url="attachment://qrcode.png",
                file=file,
                color=NEBULA_PRIMARY,
            )
        except ImportError:
            from urllib.parse import quote
            url = f"https://api.qrserver.com/v1/create-qr-code/?size=300x300&data={quote(text[:500])}"
            await send_cv2(
                ctx,
                title="📱 QR Code Generated",
                description=f"Encoded: `{text[:100]}`",
                image_url=url,
                color=NEBULA_PRIMARY,
            )

    @commands.hybrid_command(name="servericon", description="Display the server's icon in high resolution.")
    @commands.guild_only()
    async def servericon(self, ctx: commands.Context):
        if not ctx.guild.icon:
            return await send_cv2(ctx, title="No Icon", description="This server has no icon.", color=NEBULA_WARNING)
        await send_cv2(ctx, title=f"🖼️ {ctx.guild.name}'s Icon", image_url=ctx.guild.icon.url, color=NEBULA_INFO)

    @commands.hybrid_command(name="serverbanner", description="Display the server's banner if set.")
    @commands.guild_only()
    async def serverbanner(self, ctx: commands.Context):
        if not ctx.guild.banner:
            return await send_cv2(ctx, title="No Banner", description="This server does not have a banner.", color=NEBULA_WARNING)
        await send_cv2(ctx, title=f"🎨 {ctx.guild.name}'s Banner", image_url=ctx.guild.banner.url, color=NEBULA_INFO)

    @commands.hybrid_command(name="userbanner", description="Display a member's profile banner.")
    async def userbanner(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        user = await self.bot.fetch_user(target.id)
        if not user.banner:
            return await send_cv2(ctx, title="No Banner", description=f"{target.display_name} does not have a banner.", color=NEBULA_WARNING)
        await send_cv2(ctx, title=f"🎨 {target.display_name}'s Banner", image_url=user.banner.url, color=NEBULA_PRIMARY)

    @commands.hybrid_command(name="createembed", description="Create a custom styled Components V2 card.")
    @commands.has_permissions(manage_messages=True)
    async def createembed(self, ctx: commands.Context, title: str, *, description: str):
        await send_cv2(ctx, title=title[:150], description=description[:1800], color=NEBULA_PRIMARY)

    @commands.hybrid_command(name="botstats", description="View live Nebula Manager runtime & command statistics.")
    async def botstats(self, ctx: commands.Context):
        guilds = len(self.bot.guilds)
        users = sum(g.member_count or 0 for g in self.bot.guilds)
        cmds = len(list(self.bot.commands))
        latency = round(self.bot.latency * 1000) if self.bot.latency else 0
        await send_cv2(
            ctx,
            title="⚡ Nebula Manager • System Diagnostics",
            fields=[
                ("Servers", f"`{guilds:,}`"),
                ("Users", f"`{users:,}`"),
                ("Commands", f"`{cmds:,}`"),
                ("Gateway Ping", f"`{latency} ms`"),
            ],
            color=NEBULA_INFO,
            thumbnail_url=self.bot.user.display_avatar.url if self.bot.user else None,
        )

    @commands.hybrid_command(name="checkperms", description="Inspect a member's key permissions in this channel.")
    @commands.guild_only()
    async def checkperms(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        p = ctx.channel.permissions_for(target)
        key_perms = [
            ("Administrator", p.administrator),
            ("Manage Server", p.manage_guild),
            ("Manage Roles", p.manage_roles),
            ("Manage Channels", p.manage_channels),
            ("Kick Members", p.kick_members),
            ("Ban Members", p.ban_members),
            ("Manage Messages", p.manage_messages),
        ]
        lines = [f"{'✅' if val else '❌'} **{name}**" for name, val in key_perms]
        await send_cv2(
            ctx,
            title=f"🔐 Permissions • {target.display_name}",
            description="\n".join(lines),
            color=NEBULA_PRIMARY,
            thumbnail_url=target.display_avatar.url,
        )

    @commands.hybrid_command(name="announce", description="Broadcast an announcement card to a channel.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def announce(self, ctx: commands.Context, channel: discord.TextChannel, *, message: str):
        await send_cv2(
            channel,
            title="📢 Announcement",
            description=message[:1800],
            color=NEBULA_GOLD,
            footer=f"Announced by {ctx.author.display_name}",
        )
        await send_cv2(ctx, title="✅ Sent", description=f"Announcement posted in {channel.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="dm", description="Admin: Send a direct message card to a member.")
    @commands.has_permissions(administrator=True)
    async def dm(self, ctx: commands.Context, member: discord.Member, *, message: str):
        try:
            await send_cv2(member, title=f"✉️ Message from {ctx.guild.name if ctx.guild else 'Staff'}", description=message[:1800], color=NEBULA_INFO)
            await send_cv2(ctx, title="✅ DM Delivered", description=f"Sent message to {member.mention}.", color=NEBULA_SUCCESS)
        except Exception as e:
            await send_cv2(ctx, title="❌ DM Failed", description=f"Could not DM {member.mention}: `{e}`", color=NEBULA_ERROR)

    @commands.hybrid_command(name="setsupport", description="Admin: Set the server support invite or instructions.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setsupport(self, ctx: commands.Context, *, text: str):
        self.db.execute(
            "INSERT INTO shop_settings_pro (guild_id, support_text) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET support_text=excluded.support_text",
            (ctx.guild.id, text[:1000]),
        )
        self.db.commit()
        await send_cv2(ctx, title="✅ Support Info Updated", description=text[:1000], color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="support", description="Get server support information.")
    @commands.guild_only()
    async def support(self, ctx: commands.Context):
        r = self.db.execute("SELECT support_text FROM shop_settings_pro WHERE guild_id=?", (ctx.guild.id,)).fetchone()
        txt = r["support_text"] if r else "Open a ticket or contact a staff member for assistance."
        await send_cv2(ctx, title="🛟 Support", description=txt, color=NEBULA_INFO)

    @commands.hybrid_command(name="setavatar", description="Owner: Update the bot's avatar from an image URL.")
    @commands.is_owner()
    async def setavatar(self, ctx: commands.Context, url: str):
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return await send_cv2(ctx, title="Error", description="Failed to fetch image.", color=NEBULA_ERROR)
                data = await resp.read()
        await self.bot.user.edit(avatar=data)
        await send_cv2(ctx, title="✅ Avatar Updated", description="Bot avatar has been changed.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setbanner", description="Owner: Update the bot's banner from an image URL.")
    @commands.is_owner()
    async def setbanner(self, ctx: commands.Context, url: str):
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status != 200:
                    return await send_cv2(ctx, title="Error", description="Failed to fetch image.", color=NEBULA_ERROR)
                data = await resp.read()
        await self.bot.user.edit(banner=data)
        await send_cv2(ctx, title="✅ Banner Updated", description="Bot banner has been changed.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="warn", description="Warn a member and record it in the database.")
    @commands.has_permissions(moderate_members=True)
    @commands.guild_only()
    async def warn(self, ctx: commands.Context, member: discord.Member, *, reason: str = "No reason provided"):
        cur = self.db.execute(
            "INSERT INTO warnings (guild_id, user_id, moderator_id, reason, created_at) VALUES (?, ?, ?, ?, ?)",
            (ctx.guild.id, member.id, ctx.author.id, reason[:400], time.time()),
        )
        self.db.commit()
        cnt = self.db.execute("SELECT COUNT(*) AS c FROM warnings WHERE guild_id=? AND user_id=?", (ctx.guild.id, member.id)).fetchone()["c"]
        await send_cv2(
            ctx,
            title=f"⚠️ Warning #{cur.lastrowid} Issued",
            fields=[
                ("Member", member.mention),
                ("Moderator", ctx.author.mention),
                ("Reason", reason[:400]),
                ("Total Warnings", f"`{cnt}`"),
            ],
            color=NEBULA_WARNING,
        )

    @commands.hybrid_command(name="warnings", description="View a member's recorded warnings.")
    @commands.guild_only()
    async def warnings(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        rows = self.db.execute(
            "SELECT * FROM warnings WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 15",
            (ctx.guild.id, target.id),
        ).fetchall()
        if not rows:
            return await send_cv2(ctx, title=f"🛡️ {target.display_name}'s Warnings", description="Clean record — 0 warnings!", color=NEBULA_SUCCESS)
        lines = [f"`#{r['id']}` by <@{r['moderator_id']}>: {r['reason']}" for r in rows]
        await send_cv2(ctx, title=f"⚠️ {target.display_name}'s Warnings ({len(rows)})", description="\n".join(lines), color=NEBULA_WARNING)

    @commands.hybrid_command(name="clearwarnings", description="Clear all warnings for a member.")
    @commands.has_permissions(moderate_members=True)
    @commands.guild_only()
    async def clearwarnings(self, ctx: commands.Context, member: discord.Member):
        cur = self.db.execute("DELETE FROM warnings WHERE guild_id=? AND user_id=?", (ctx.guild.id, member.id))
        self.db.commit()
        await send_cv2(ctx, title="🧹 Warnings Cleared", description=f"Cleared `{cur.rowcount}` warnings for {member.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setmodlog", description="Set the server moderation log channel.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setmodlog(self, ctx: commands.Context, channel: discord.TextChannel):
        self.db.execute(
            "INSERT INTO bot_logs_config (guild_id, channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id",
            (ctx.guild.id, channel.id),
        )
        self.db.commit()
        await send_cv2(ctx, title="✅ Mod Log Set", description=f"Moderation logs set to {channel.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setbotlogs", description="Set the bot activity log channel.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setbotlogs(self, ctx: commands.Context, channel: discord.TextChannel):
        self.db.execute(
            "INSERT INTO bot_logs_config (guild_id, channel_id) VALUES (?, ?) ON CONFLICT(guild_id) DO UPDATE SET channel_id=excluded.channel_id",
            (ctx.guild.id, channel.id),
        )
        self.db.commit()
        await send_cv2(ctx, title="✅ Bot Logs Set", description=f"Bot logs will be sent to {channel.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="botlogs", description="View the configured bot log channel.")
    @commands.guild_only()
    async def botlogs(self, ctx: commands.Context):
        r = self.db.execute("SELECT channel_id FROM bot_logs_config WHERE guild_id=?", (ctx.guild.id,)).fetchone()
        desc = f"Current log channel: <#{r['channel_id']}>" if r and r["channel_id"] else "Not configured yet. Use `$setbotlogs #channel`."
        await send_cv2(ctx, title="📋 Bot Logs Configuration", description=desc, color=NEBULA_INFO)


async def setup(bot: commands.Bot):
    await bot.add_cog(UtilityExtraCog(bot))
