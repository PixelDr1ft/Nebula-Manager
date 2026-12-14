"""Nebula Manager — Economy Cog (Components V2)."""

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
    NEBULA_WARNING,
    NebulaPaginatedCV2View,
    send_cv2,
)
from utils.nebula_db import get_db


class EconomyCog(commands.Cog, name="Economy"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = get_db()

    def _ensure_user(self, guild_id: int, user_id: int) -> dict:
        row = self.db.execute(
            "SELECT * FROM economy_users WHERE guild_id=? AND user_id=?",
            (guild_id, user_id),
        ).fetchone()
        if row is None:
            self.db.execute(
                "INSERT INTO economy_users (guild_id, user_id) VALUES (?, ?)",
                (guild_id, user_id),
            )
            self.db.commit()
            row = self.db.execute(
                "SELECT * FROM economy_users WHERE guild_id=? AND user_id=?",
                (guild_id, user_id),
            ).fetchone()
        return dict(row)

    def _add_wallet(self, guild_id: int, user_id: int, amount: int) -> int:
        u = self._ensure_user(guild_id, user_id)
        new_wallet = max(0, u["wallet"] + amount)
        self.db.execute(
            "UPDATE economy_users SET wallet=? WHERE guild_id=? AND user_id=?",
            (new_wallet, guild_id, user_id),
        )
        self.db.commit()
        return new_wallet

    @commands.hybrid_command(name="balance", aliases=["wallet", "coins"], description="Check your or another member's Nebula Coin balance.")
    @commands.guild_only()
    async def balance(self, ctx: commands.Context, member: Optional[discord.Member] = None):
        target = member or ctx.author
        u = self._ensure_user(ctx.guild.id, target.id)
        total = u["wallet"] + u["bank"]
        await send_cv2(
            ctx,
            title=f"💰 {target.display_name}'s Balance",
            description="Your Nebula Economy overview:",
            fields=[
                ("💵 Wallet", f"`{u['wallet']:,}` NC"),
                ("🏦 Bank", f"`{u['bank']:,}` NC"),
                ("💎 Net Worth", f"`{total:,}` NC"),
            ],
            color=NEBULA_GOLD,
            thumbnail_url=target.display_avatar.url,
            footer="Nebula Economy • Earn with daily, work, beg, slots!",
        )

    @commands.hybrid_command(name="daily", description="Claim your daily Nebula Coin reward.")
    @commands.guild_only()
    async def daily(self, ctx: commands.Context):
        u = self._ensure_user(ctx.guild.id, ctx.author.id)
        now = time.time()
        cd = 86400 - (now - u["last_daily"])
        if cd > 0:
            hrs, rem = divmod(int(cd), 3600)
            mins = rem // 60
            return await send_cv2(
                ctx,
                title="⏳ Daily Cooldown",
                description=f"You already claimed your daily reward. Come back in **{hrs}h {mins}m**.",
                color=NEBULA_WARNING,
            )
        reward = random.randint(400, 900)
        new_bal = u["wallet"] + reward
        self.db.execute(
            "UPDATE economy_users SET wallet=?, last_daily=? WHERE guild_id=? AND user_id=?",
            (new_bal, now, ctx.guild.id, ctx.author.id),
        )
        self.db.commit()
        await send_cv2(
            ctx,
            title="🎁 Daily Reward Claimed!",
            description=f"You received **`+{reward:,}` NC**!\nNew wallet balance: **`{new_bal:,}` NC**.",
            color=NEBULA_SUCCESS,
            thumbnail_url=ctx.author.display_avatar.url,
        )

    @commands.hybrid_command(name="work", description="Work a shift to earn Nebula Coins.")
    @commands.guild_only()
    async def work(self, ctx: commands.Context):
        u = self._ensure_user(ctx.guild.id, ctx.author.id)
        now = time.time()
        cd = 1800 - (now - u["last_work"])
        if cd > 0:
            return await send_cv2(
                ctx,
                title="⏳ Rest Up",
                description=f"You can work again in **{int(cd // 60)}m {int(cd % 60)}s**.",
                color=NEBULA_WARNING,
            )
        jobs = [
            "shipped a Discord bot update",
            "moderated a busy server",
            "designed a Components V2 dashboard",
            "processed middleman escrow tickets",
            "verified 15 customer orders",
        ]
        pay = random.randint(150, 450)
        new_bal = u["wallet"] + pay
        self.db.execute(
            "UPDATE economy_users SET wallet=?, last_work=? WHERE guild_id=? AND user_id=?",
            (new_bal, now, ctx.guild.id, ctx.author.id),
        )
        self.db.commit()
        await send_cv2(
            ctx,
            title="🛠️ Shift Complete",
            description=f"You {random.choice(jobs)} and earned **`+{pay:,}` NC**!\nWallet: **`{new_bal:,}` NC**",
            color=NEBULA_SUCCESS,
        )

    @commands.hybrid_command(name="beg", description="Beg for a few spare Nebula Coins.")
    @commands.guild_only()
    async def beg(self, ctx: commands.Context):
        u = self._ensure_user(ctx.guild.id, ctx.author.id)
        now = time.time()
        cd = 300 - (now - u["last_beg"])
        if cd > 0:
            return await send_cv2(
                ctx,
                title="⏳ Slow Down",
                description=f"Try begging again in **{int(cd)}s**.",
                color=NEBULA_WARNING,
            )
        if random.random() < 0.75:
            amt = random.randint(25, 140)
            new_bal = u["wallet"] + amt
            self.db.execute(
                "UPDATE economy_users SET wallet=?, last_beg=? WHERE guild_id=? AND user_id=?",
                (new_bal, now, ctx.guild.id, ctx.author.id),
            )
            self.db.commit()
            await send_cv2(ctx, title="🪙 Kind Stranger", description=f"A generous member tossed you **`+{amt:,}` NC**!", color=NEBULA_INFO)
        else:
            self.db.execute(
                "UPDATE economy_users SET last_beg=? WHERE guild_id=? AND user_id=?",
                (now, ctx.guild.id, ctx.author.id),
            )
            self.db.commit()
            await send_cv2(ctx, title="😅 No Luck", description="Everyone walked right past you. Try again later!", color=NEBULA_ERROR)

    @commands.hybrid_command(name="crime", description="Take a risky chance for big Nebula Coins.")
    @commands.guild_only()
    async def crime(self, ctx: commands.Context):
        u = self._ensure_user(ctx.guild.id, ctx.author.id)
        now = time.time()
        cd = 3600 - (now - u["last_crime"])
        if cd > 0:
            return await send_cv2(
                ctx,
                title="⏳ Heat Is Too High",
                description=f"Lay low for **{int(cd // 60)}m** before trying again.",
                color=NEBULA_WARNING,
            )
        if random.random() < 0.55:
            amt = random.randint(300, 900)
            new_bal = u["wallet"] + amt
            msg = f"🎭 You pulled off a clean heist and got **`+{amt:,}` NC**!"
            col = NEBULA_SUCCESS
        else:
            fine = min(u["wallet"], random.randint(150, 400))
            new_bal = u["wallet"] - fine
            msg = f"🚨 Busted! You paid a **`-{fine:,}` NC** fine."
            col = NEBULA_ERROR
        self.db.execute(
            "UPDATE economy_users SET wallet=?, last_crime=? WHERE guild_id=? AND user_id=?",
            (new_bal, now, ctx.guild.id, ctx.author.id),
        )
        self.db.commit()
        await send_cv2(ctx, title="🕶️ Crime Result", description=f"{msg}\nWallet: **`{new_bal:,}` NC**", color=col)

    @commands.hybrid_command(name="rob", description="Attempt to rob another member's wallet.")
    @commands.guild_only()
    async def rob(self, ctx: commands.Context, target: discord.Member):
        if target.id == ctx.author.id or target.bot:
            return await send_cv2(ctx, title="Invalid Target", description="Pick another real server member to rob.", color=NEBULA_ERROR)
        me = self._ensure_user(ctx.guild.id, ctx.author.id)
        victim = self._ensure_user(ctx.guild.id, target.id)
        now = time.time()
        cd = 3600 - (now - me["last_rob"])
        if cd > 0:
            return await send_cv2(ctx, title="⏳ Cooldown", description=f"Wait **{int(cd // 60)}m** before robbing again.", color=NEBULA_WARNING)
        if victim["wallet"] < 100:
            return await send_cv2(ctx, title="💸 Not Worth It", description=f"{target.display_name} has less than `100` NC in their wallet.", color=NEBULA_WARNING)

        if random.random() < 0.45:
            steal = random.randint(50, max(50, int(victim["wallet"] * 0.35)))
            self.db.execute("UPDATE economy_users SET wallet=wallet-? WHERE guild_id=? AND user_id=?", (steal, ctx.guild.id, target.id))
            self.db.execute("UPDATE economy_users SET wallet=wallet+?, last_rob=? WHERE guild_id=? AND user_id=?", (steal, now, ctx.guild.id, ctx.author.id))
            self.db.commit()
            await send_cv2(ctx, title="💰 Robbery Success!", description=f"You swiped **`{steal:,}` NC** from {target.mention}!", color=NEBULA_SUCCESS)
        else:
            fine = min(me["wallet"], 200)
            self.db.execute("UPDATE economy_users SET wallet=wallet-?, last_rob=? WHERE guild_id=? AND user_id=?", (fine, now, ctx.guild.id, ctx.author.id))
            self.db.commit()
            await send_cv2(ctx, title="🚓 Caught Red-Handed!", description=f"You failed to rob {target.mention} and lost **`{fine:,}` NC**!", color=NEBULA_ERROR)

    @commands.hybrid_command(name="deposit", aliases=["dep"], description="Deposit Nebula Coins from wallet to bank.")
    @commands.guild_only()
    async def deposit(self, ctx: commands.Context, amount: str):
        u = self._ensure_user(ctx.guild.id, ctx.author.id)
        amt = u["wallet"] if amount.lower() in {"all", "max"} else int(amount) if amount.isdigit() else 0
        if amt <= 0 or amt > u["wallet"]:
            return await send_cv2(ctx, title="Invalid Amount", description="Specify a valid amount within your wallet balance (or `all`).", color=NEBULA_ERROR)
        self.db.execute(
            "UPDATE economy_users SET wallet=wallet-?, bank=bank+? WHERE guild_id=? AND user_id=?",
            (amt, amt, ctx.guild.id, ctx.author.id),
        )
        self.db.commit()
        await send_cv2(ctx, title="🏦 Deposited", description=f"Moved **`{amt:,}` NC** into your bank.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="withdraw", aliases=["wd"], description="Withdraw Nebula Coins from bank to wallet.")
    @commands.guild_only()
    async def withdraw(self, ctx: commands.Context, amount: str):
        u = self._ensure_user(ctx.guild.id, ctx.author.id)
        amt = u["bank"] if amount.lower() in {"all", "max"} else int(amount) if amount.isdigit() else 0
        if amt <= 0 or amt > u["bank"]:
            return await send_cv2(ctx, title="Invalid Amount", description="Specify a valid amount within your bank balance (or `all`).", color=NEBULA_ERROR)
        self.db.execute(
            "UPDATE economy_users SET bank=bank-?, wallet=wallet+? WHERE guild_id=? AND user_id=?",
            (amt, amt, ctx.guild.id, ctx.author.id),
        )
        self.db.commit()
        await send_cv2(ctx, title="💵 Withdrawn", description=f"Withdrew **`{amt:,}` NC** to your wallet.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="paycoins", aliases=["givecoins"], description="Send Nebula Coins to another member.")
    @commands.guild_only()
    async def paycoins(self, ctx: commands.Context, member: discord.Member, amount: int):
        if member.id == ctx.author.id or member.bot or amount <= 0:
            return await send_cv2(ctx, title="Invalid Transfer", description="Provide a valid member and positive amount.", color=NEBULA_ERROR)
        sender = self._ensure_user(ctx.guild.id, ctx.author.id)
        if sender["wallet"] < amount:
            return await send_cv2(ctx, title="Insufficient Funds", description=f"You only have `{sender['wallet']:,}` NC in your wallet.", color=NEBULA_ERROR)
        self._ensure_user(ctx.guild.id, member.id)
        self.db.execute("UPDATE economy_users SET wallet=wallet-? WHERE guild_id=? AND user_id=?", (amount, ctx.guild.id, ctx.author.id))
        self.db.execute("UPDATE economy_users SET wallet=wallet+? WHERE guild_id=? AND user_id=?", (amount, ctx.guild.id, member.id))
        self.db.commit()
        await send_cv2(
            ctx,
            title="💸 Payment Sent",
            description=f"{ctx.author.mention} sent **`{amount:,}` NC** to {member.mention}.",
            color=NEBULA_SUCCESS,
        )

    @commands.hybrid_command(name="slots", description="Spin the Nebula slot machine.")
    @commands.guild_only()
    async def slots(self, ctx: commands.Context, bet: int = 50):
        if bet <= 0:
            return await send_cv2(ctx, title="Invalid Bet", description="Bet must be greater than 0.", color=NEBULA_ERROR)
        u = self._ensure_user(ctx.guild.id, ctx.author.id)
        if u["wallet"] < bet:
            return await send_cv2(ctx, title="Insufficient Funds", description=f"You need `{bet:,}` NC in your wallet.", color=NEBULA_ERROR)
        icons = ["🍒", "🍋", "🍇", "💎", "7️⃣", "⚡"]
        roll = [random.choice(icons) for _ in range(3)]
        if roll[0] == roll[1] == roll[2]:
            mult = 5 if roll[0] == "7️⃣" else 4 if roll[0] == "💎" else 3
            win = bet * mult
            delta = win - bet
            text = f"🎉 **JACKPOT!** (`{mult}x`) You won **`+{win:,}` NC**!"
            col = NEBULA_GOLD
        elif len(set(roll)) == 2:
            win = int(bet * 1.5)
            delta = win - bet
            text = f"✨ **Two of a kind!** You won **`+{win:,}` NC**!"
            col = NEBULA_SUCCESS
        else:
            delta = -bet
            text = f"💨 Better luck next spin! Lost **`-{bet:,}` NC**."
            col = NEBULA_ERROR
        new_bal = self._add_wallet(ctx.guild.id, ctx.author.id, delta)
        await send_cv2(
            ctx,
            title="🎰 Nebula Slots",
            description=f"**[ {' | '.join(roll)} ]**\n\n{text}\nWallet: **`{new_bal:,}` NC**",
            color=col,
        )

    @commands.hybrid_command(name="baltop", aliases=["rich", "economytop"], description="View the richest members in the server.")
    @commands.guild_only()
    async def baltop(self, ctx: commands.Context):
        rows = self.db.execute(
            "SELECT user_id, wallet, bank, (wallet + bank) AS total FROM economy_users WHERE guild_id=? ORDER BY total DESC LIMIT 50",
            (ctx.guild.id,),
        ).fetchall()
        if not rows:
            return await send_cv2(ctx, title="🏆 Economy Leaderboard", description="No economy data yet. Run `$daily` or `$work`!", color=NEBULA_INFO)
        pages = []
        chunk = 10
        for i in range(0, len(rows), chunk):
            lines = []
            for idx, r in enumerate(rows[i : i + chunk], start=i + 1):
                medal = "🥇" if idx == 1 else "🥈" if idx == 2 else "🥉" if idx == 3 else f"`#{idx}`"
                lines.append(f"{medal} <@{r['user_id']}> — **{r['total']:,} NC** (`{r['wallet']:,}` 💵 / `{r['bank']:,}` 🏦)")
            pages.append(("🏆 Economy Leaderboard", "\n".join(lines)))
        view = NebulaPaginatedCV2View(ctx.author.id, pages, color=NEBULA_GOLD, thumbnail_url=ctx.guild.icon.url if ctx.guild.icon else None)
        await send_cv2(ctx, view=view)

    @commands.hybrid_command(name="infcash", description="Admin: Grant yourself 1,000,000 Nebula Coins.")
    @commands.has_permissions(administrator=True)
    @commands.guild_only()
    async def infcash(self, ctx: commands.Context):
        new_bal = self._add_wallet(ctx.guild.id, ctx.author.id, 1_000_000)
        await send_cv2(ctx, title="♾️ Admin Grant", description=f"Added `1,000,000` NC. Wallet: **`{new_bal:,}` NC**.", color=NEBULA_PRIMARY)

    @commands.hybrid_command(name="addcash", description="Admin: Add Nebula Coins to a member.")
    @commands.has_permissions(administrator=True)
    @commands.guild_only()
    async def addcash(self, ctx: commands.Context, member: discord.Member, amount: int):
        new_bal = self._add_wallet(ctx.guild.id, member.id, amount)
        await send_cv2(ctx, title="💵 Cash Added", description=f"Added `{amount:,}` NC to {member.mention}. Wallet: **`{new_bal:,}` NC**.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setcash", description="Admin: Set a member's wallet balance.")
    @commands.has_permissions(administrator=True)
    @commands.guild_only()
    async def setcash(self, ctx: commands.Context, member: discord.Member, amount: int):
        self._ensure_user(ctx.guild.id, member.id)
        val = max(0, amount)
        self.db.execute("UPDATE economy_users SET wallet=? WHERE guild_id=? AND user_id=?", (val, ctx.guild.id, member.id))
        self.db.commit()
        await send_cv2(ctx, title="⚙️ Balance Updated", description=f"Set {member.mention}'s wallet to **`{val:,}` NC**.", color=NEBULA_INFO)


async def setup(bot: commands.Bot):
    await bot.add_cog(EconomyCog(bot))
