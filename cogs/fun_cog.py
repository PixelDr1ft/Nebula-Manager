"""Nebula Manager — Fun & Interactive Cog (Components V2)."""

from __future__ import annotations

import random
from typing import Optional
import discord
from discord.ext import commands

from ui.cv2 import (
    NEBULA_ERROR,
    NEBULA_GOLD,
    NEBULA_INFO,
    NEBULA_PRIMARY,
    NEBULA_SUCCESS,
    send_cv2,
)


class FunCog(commands.Cog, name="Fun"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.hybrid_command(name="8ball", description="Ask the magic 8-ball a question.")
    async def eightball(self, ctx: commands.Context, *, question: str):
        answers = [
            "It is certain.", "Without a doubt.", "Yes, definitely!",
            "Most likely.", "Ask again later.", "Cannot predict now.",
            "Don't count on it.", "My sources say no.", "Very doubtful.",
        ]
        await send_cv2(
            ctx,
            title="🎱 Magic 8-Ball",
            fields=[("Question", question[:300]), ("Answer", f"**{random.choice(answers)}**")],
            color=NEBULA_PRIMARY,
        )

    @commands.hybrid_command(name="coinflip", aliases=["cf", "flip"], description="Flip a coin.")
    async def coinflip(self, ctx: commands.Context):
        res = random.choice(["Heads 🪙", "Tails 🪙"])
        await send_cv2(ctx, title="🪙 Coin Flip", description=f"The coin landed on **{res}**!", color=NEBULA_GOLD)

    @commands.hybrid_command(name="roll", aliases=["dice"], description="Roll a dice (e.g. 6, 20, 100).")
    async def roll(self, ctx: commands.Context, sides: int = 6):
        sides = max(2, min(10000, sides))
        val = random.randint(1, sides)
        await send_cv2(ctx, title="🎲 Dice Roll", description=f"Rolled a **d{sides}** and got **`{val}`**!", color=NEBULA_INFO)

    @commands.hybrid_command(name="roast", description="Send a lighthearted roast to a member.")
    async def roast(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        roasts = [
            "looks like they try to `ctrl+z` real life conversations.",
            "brings a spoon to a syntax error fight.",
            "has Wi-Fi slower than a sleeping snail.",
            "is the reason tutorials have a 'Step 0: plug it in' section.",
        ]
        await send_cv2(ctx, title="🔥 Roast", description=f"{target.mention} {random.choice(roasts)}", color=NEBULA_ERROR)

    @commands.hybrid_command(name="hi", description="Say hello with a Nebula greeting card.")
    async def hi(self, ctx: commands.Context):
        await send_cv2(
            ctx,
            title="👋 Hey there!",
            description=f"Hello {ctx.author.mention}! Welcome to **Nebula Manager**.",
            color=NEBULA_SUCCESS,
            thumbnail_url=ctx.author.display_avatar.url,
        )

    @commands.hybrid_command(name="sayembed", description="Send a styled Components V2 announcement card.")
    @commands.has_permissions(manage_messages=True)
    async def sayembed(self, ctx: commands.Context, title: str, *, message: str):
        await send_cv2(ctx, title=title[:150], description=message[:1800], color=NEBULA_PRIMARY)

    @commands.hybrid_command(name="hack", description="Fake-hack a member for fun.")
    async def hack(self, ctx: commands.Context, member: discord.Member):
        fake_ip = f"192.168.{random.randint(1,254)}.{random.randint(1,254)}"
        await send_cv2(
            ctx,
            title=f"💻 Hacking {member.display_name}...",
            description=(
                f"• Bypassing firewall... `Done`\n"
                f"• Local IP: `{fake_ip}`\n"
                f"• Most used emoji: `💀`\n"
                f"• Secret status: `100% Certified Gamer`"
            ),
            color=NEBULA_SUCCESS,
        )

    @commands.hybrid_command(name="whisper", description="Send an anonymous-style whisper card in chat.")
    async def whisper(self, ctx: commands.Context, member: discord.Member, *, message: str):
        await send_cv2(
            ctx,
            title="🤫 Whisper",
            description=f"To {member.mention}: *{message[:500]}*",
            color=NEBULA_INFO,
        )

    @commands.hybrid_command(name="quickpoll", description="Create a quick yes/no reaction poll.")
    async def quickpoll(self, ctx: commands.Context, *, question: str):
        msg = await send_cv2(
            ctx,
            title="📊 Quick Poll",
            description=question[:1000],
            color=NEBULA_PRIMARY,
            footer=f"Asked by {ctx.author.display_name}",
        )
        if msg:
            for emoji in ("👍", "👎", "🤷"):
                try:
                    await msg.add_reaction(emoji)
                except Exception:
                    pass


async def setup(bot: commands.Bot):
    await bot.add_cog(FunCog(bot))
