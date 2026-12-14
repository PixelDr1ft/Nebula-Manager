"""Nebula Manager — Interactive Games & Events Cog (Components V2)."""

from __future__ import annotations

import asyncio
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
    send_cv2,
)

WORDS = [
    "nebula", "galaxy", "discord", "python", "quantum", "rocket", "meteor",
    "phoenix", "crystal", "diamond", "shadow", "cipher", "horizon", "thunder",
]


class GamesCog(commands.Cog, name="Games"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.active_games: dict[int, str] = {}

    @commands.hybrid_command(name="rps", description="Play Rock, Paper, Scissors against Nebula.")
    async def rps(self, ctx: commands.Context, choice: str):
        c = choice.lower().strip()
        aliases = {"r": "rock", "p": "paper", "s": "scissors"}
        c = aliases.get(c, c)
        if c not in {"rock", "paper", "scissors"}:
            return await send_cv2(ctx, title="Invalid Choice", description="Choose `rock`, `paper`, or `scissors`.", color=NEBULA_ERROR)
        bot_c = random.choice(["rock", "paper", "scissors"])
        emoji = {"rock": "🪨", "paper": "📄", "scissors": "✂️"}
        if c == bot_c:
            res, col = "🤝 **It's a Tie!**", NEBULA_INFO
        elif (c == "rock" and bot_c == "scissors") or (c == "paper" and bot_c == "rock") or (c == "scissors" and bot_c == "paper"):
            res, col = "🎉 **You Win!**", NEBULA_SUCCESS
        else:
            res, col = "💀 **Nebula Wins!**", NEBULA_ERROR
        await send_cv2(
            ctx,
            title="✂️ Rock Paper Scissors",
            description=f"You chose {emoji[c]} **{c.title()}**\nNebula chose {emoji[bot_c]} **{bot_c.title()}**\n\n{res}",
            color=col,
        )

    @commands.hybrid_command(name="highlow", description="Guess if the next number (1-100) is higher or lower.")
    async def highlow(self, ctx: commands.Context, guess: str):
        g = guess.lower().strip()
        if g not in {"high", "higher", "low", "lower", "h", "l"}:
            return await send_cv2(ctx, title="How to Play", description="Run `$highlow higher` or `$highlow lower`.", color=NEBULA_INFO)
        shown = random.randint(15, 85)
        secret = random.randint(1, 100)
        want_high = g in {"high", "higher", "h"}
        won = (secret > shown and want_high) or (secret < shown and not want_high)
        await send_cv2(
            ctx,
            title="🃏 High-Low",
            description=f"Hint number: **`{shown}`**\nSecret number: **`{secret}`**\n\n{'🎉 **You guessed right!**' if won else '❌ **Wrong guess!**'}",
            color=NEBULA_SUCCESS if won else NEBULA_ERROR,
        )

    @commands.hybrid_command(name="roulette", description="Spin the roulette wheel (red, black, or green).")
    async def roulette(self, ctx: commands.Context, color_pick: str = "red"):
        pick = color_pick.lower().strip()
        if pick not in {"red", "black", "green"}:
            return await send_cv2(ctx, title="Invalid Pick", description="Pick `red`, `black`, or `green`.", color=NEBULA_ERROR)
        roll = random.choices(["red", "black", "green"], weights=[48, 48, 4])[0]
        won = pick == roll
        em = {"red": "🔴", "black": "⚫", "green": "🟢"}
        await send_cv2(
            ctx,
            title="🎡 Nebula Roulette",
            description=f"Ball landed on {em[roll]} **{roll.upper()}**!\nYour pick: {em[pick]} **{pick.upper()}**\n\n{'🎉 **Winner!**' if won else '💨 **Better luck next spin!**'}",
            color=NEBULA_GOLD if won else NEBULA_ERROR,
        )

    @commands.hybrid_command(name="blackjack", aliases=["bj"], description="Play a quick hand of Blackjack against the dealer.")
    async def blackjack(self, ctx: commands.Context):
        draw = lambda: random.choice([2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11])
        player = [draw(), draw()]
        dealer = [draw(), draw()]
        p_tot = sum(player)
        d_tot = sum(dealer)
        while d_tot < 17:
            dealer.append(draw())
            d_tot = sum(dealer)
        if p_tot > 21:
            res, col = "💥 Bust! Dealer wins.", NEBULA_ERROR
        elif d_tot > 21 or p_tot > d_tot:
            res, col = "🎉 You beat the dealer!", NEBULA_SUCCESS
        elif p_tot == d_tot:
            res, col = "🤝 Push (Tie)!", NEBULA_INFO
        else:
            res, col = "💀 Dealer wins!", NEBULA_ERROR
        await send_cv2(
            ctx,
            title="🃏 Blackjack",
            fields=[
                ("Your Hand", f"`{player}` → **{p_tot}**"),
                ("Dealer Hand", f"`{dealer}` → **{d_tot}**"),
                ("Result", res),
            ],
            color=col,
        )

    @commands.hybrid_command(name="mines", description="Play a quick 5x5 Mines grid preview.")
    async def mines(self, ctx: commands.Context, bombs: int = 5):
        bombs = max(1, min(20, bombs))
        cells = ["💣"] * bombs + ["💎"] * (25 - bombs)
        random.shuffle(cells)
        grid = "\n".join(" ".join(cells[r * 5 : (r + 1) * 5]) for r in range(5))
        await send_cv2(
            ctx,
            title=f"💣 Mines ({bombs} Bombs)",
            description=f"{grid}\n\n-# Safe gems: `{25 - bombs}/25`",
            color=NEBULA_PRIMARY,
        )

    @commands.hybrid_command(name="connect4", description="Challenge a member to Connect 4.")
    @commands.guild_only()
    async def connect4(self, ctx: commands.Context, opponent: discord.Member):
        board = "\n".join("⚪ " * 7 for _ in range(6))
        await send_cv2(
            ctx,
            title="🔴 Connect 4",
            description=f"{ctx.author.mention} (🔴) vs {opponent.mention} (🟡)\n\n{board}",
            color=NEBULA_GOLD,
        )

    @commands.hybrid_command(name="wordle", description="Start a 5-letter Wordle challenge.")
    async def wordle(self, ctx: commands.Context, guess: Optional[str] = None):
        target = random.choice(["SPACE", "ORBIT", "LASER", "COMET", "STARS", "FLAME"])
        if not guess:
            return await send_cv2(ctx, title="🟩 Wordle", description="Run `$wordle <5-letter-word>` to test a guess!", color=NEBULA_INFO)
        g = guess.upper().strip()[:5]
        if len(g) != 5:
            return await send_cv2(ctx, title="Invalid Word", description="Please enter a 5-letter word.", color=NEBULA_ERROR)
        row = []
        for i, ch in enumerate(g):
            if ch == target[i]:
                row.append("🟩")
            elif ch in target:
                row.append("🟨")
            else:
                row.append("⬛")
        await send_cv2(
            ctx,
            title="🟩 Nebula Wordle",
            description=f"Guess: **`{g}`**\nResult: {''.join(row)}\nTarget: ||`{target}`||",
            color=NEBULA_SUCCESS if g == target else NEBULA_PRIMARY,
        )

    @commands.hybrid_command(name="hangman", description="Play a round of Hangman.")
    async def hangman(self, ctx: commands.Context):
        word = random.choice(WORDS)
        revealed = " ".join(c if i in {0, len(word) - 1} else "_" for i, c in enumerate(word))
        await send_cv2(
            ctx,
            title="🪢 Hangman",
            description=f"Word: `{revealed}` (`{len(word)}` letters)\nAnswer: ||`{word}`||",
            color=NEBULA_PRIMARY,
        )

    @commands.hybrid_command(name="memory", description="Test your memory with a sequence challenge.")
    async def memory(self, ctx: commands.Context):
        seq = " ".join(random.choices(["🔴", "🔵", "🟢", "🟡", "🟣"], k=5))
        await send_cv2(ctx, title="🧠 Memory Sequence", description=f"Memorize this:\n\n{seq}", color=NEBULA_INFO)

    @commands.hybrid_command(name="duel", description="Duel another member in a randomized arena battle.")
    @commands.guild_only()
    async def duel(self, ctx: commands.Context, opponent: discord.Member):
        if opponent.id == ctx.author.id:
            return await send_cv2(ctx, title="Invalid Duel", description="You cannot duel yourself.", color=NEBULA_ERROR)
        winner = random.choice([ctx.author, opponent])
        loser = opponent if winner == ctx.author else ctx.author
        await send_cv2(
            ctx,
            title="⚔️ Nebula Arena Duel",
            description=f"{ctx.author.mention} vs {opponent.mention}\n\n🏆 **{winner.mention}** defeated {loser.mention} with a critical strike!",
            color=NEBULA_GOLD,
        )

    @commands.hybrid_command(name="wouldyourather", aliases=["wyr"], description="Get a Would You Rather question.")
    async def wouldyourather(self, ctx: commands.Context):
        prompts = [
            ("Have unlimited Discord Nitro forever", "Have 1,000,000 Nebula Coins"),
            ("Only speak in emojis for a week", "Only type in ALL CAPS for a week"),
            ("Control time", "Read minds"),
        ]
        a, b = random.choice(prompts)
        await send_cv2(ctx, title="🤔 Would You Rather...", description=f"🅰️ **{a}**\n\n— **OR** —\n\n🅱️ **{b}**", color=NEBULA_PRIMARY)

    @commands.hybrid_command(name="scramble", description="Start a word scramble challenge in chat.")
    @commands.guild_only()
    async def scramble(self, ctx: commands.Context):
        word = random.choice(WORDS)
        chars = list(word)
        random.shuffle(chars)
        self.active_games[ctx.channel.id] = word
        await send_cv2(
            ctx,
            title="🔤 Word Scramble!",
            description=f"Unscramble this word: **`{''.join(chars).upper()}`**\nType the answer in chat within 20 seconds!",
            color=NEBULA_GOLD,
        )
        try:
            msg = await self.bot.wait_for(
                "message",
                timeout=20.0,
                check=lambda m: m.channel.id == ctx.channel.id and not m.author.bot and m.content.lower().strip() == word,
            )
            self.active_games.pop(ctx.channel.id, None)
            await send_cv2(ctx, title="🎉 Correct!", description=f"{msg.author.mention} unscrambled **`{word}`**!", color=NEBULA_SUCCESS)
        except asyncio.TimeoutError:
            if self.active_games.pop(ctx.channel.id, None):
                await send_cv2(ctx, title="⏰ Time's Up!", description=f"The word was **`{word}`**.", color=NEBULA_WARNING)

    @commands.hybrid_command(name="scramblestop", description="Stop an active word scramble in this channel.")
    @commands.guild_only()
    async def scramblestop(self, ctx: commands.Context):
        self.active_games.pop(ctx.channel.id, None)
        await send_cv2(ctx, title="🛑 Scramble Stopped", description="Cleared active scramble game.", color=NEBULA_INFO)

    @commands.hybrid_command(name="mathrace", description="Start a fast math race in chat.")
    @commands.guild_only()
    async def mathrace(self, ctx: commands.Context):
        a, b = random.randint(12, 99), random.randint(12, 99)
        ans = str(a + b)
        self.active_games[ctx.channel.id] = ans
        await send_cv2(ctx, title="🧮 Math Race!", description=f"First to solve wins:\n\n**`{a} + {b} = ?`**", color=NEBULA_PRIMARY)
        try:
            msg = await self.bot.wait_for(
                "message",
                timeout=15.0,
                check=lambda m: m.channel.id == ctx.channel.id and not m.author.bot and m.content.strip() == ans,
            )
            self.active_games.pop(ctx.channel.id, None)
            await send_cv2(ctx, title="🏆 Math Winner!", description=f"{msg.author.mention} solved it (`{ans}`)!", color=NEBULA_SUCCESS)
        except asyncio.TimeoutError:
            if self.active_games.pop(ctx.channel.id, None):
                await send_cv2(ctx, title="⏰ Time's Up!", description=f"The answer was **`{ans}`**.", color=NEBULA_WARNING)

    @commands.hybrid_command(name="mathstop", description="Stop an active math race in this channel.")
    @commands.guild_only()
    async def mathstop(self, ctx: commands.Context):
        self.active_games.pop(ctx.channel.id, None)
        await send_cv2(ctx, title="🛑 Math Race Stopped", description="Cleared active math race.", color=NEBULA_INFO)

    @commands.hybrid_command(name="trivia", description="Answer a quick trivia question.")
    async def trivia(self, ctx: commands.Context):
        qs = [
            ("What planet is known as the Red Planet?", "mars"),
            ("What language is discord.py written in?", "python"),
            ("How many bits are in a byte?", "8"),
        ]
        q, ans = random.choice(qs)
        await send_cv2(ctx, title="❓ Trivia", description=f"**{q}**\nType your answer in 15s!", color=NEBULA_INFO)
        try:
            msg = await self.bot.wait_for(
                "message",
                timeout=15.0,
                check=lambda m: m.channel.id == ctx.channel.id and not m.author.bot and m.content.lower().strip() == ans,
            )
            await send_cv2(ctx, title="🎉 Correct!", description=f"{msg.author.mention} got it (`{ans}`)!", color=NEBULA_SUCCESS)
        except asyncio.TimeoutError:
            await send_cv2(ctx, title="⏰ Time's Up!", description=f"Answer: **`{ans}`**", color=NEBULA_WARNING)

    @commands.hybrid_command(name="fasttype", description="Type the given phrase as fast as possible.")
    async def fasttype(self, ctx: commands.Context):
        phrase = random.choice(["nebula manager rocks", "components v2 ui", "fast fingers win"])
        t0 = time.time()
        await send_cv2(ctx, title="⌨️ Fast Type!", description=f"Type exactly:\n`{phrase}`", color=NEBULA_PRIMARY)
        try:
            msg = await self.bot.wait_for(
                "message",
                timeout=15.0,
                check=lambda m: m.channel.id == ctx.channel.id and not m.author.bot and m.content.strip() == phrase,
            )
            dt = time.time() - t0
            await send_cv2(ctx, title="⚡ Lightning Fast!", description=f"{msg.author.mention} typed it in **`{dt:.2f}s`**!", color=NEBULA_SUCCESS)
        except asyncio.TimeoutError:
            await send_cv2(ctx, title="⏰ Time's Up!", description="Nobody typed the phrase in time.", color=NEBULA_WARNING)

    @commands.hybrid_command(name="guessparty", description="Start a quick group guess-the-number (1-50) round.")
    async def guessparty(self, ctx: commands.Context):
        num = str(random.randint(1, 50))
        await send_cv2(ctx, title="🎉 Guess Party (1-50)", description="Guess the secret number in chat within 20s!", color=NEBULA_GOLD)
        try:
            msg = await self.bot.wait_for(
                "message",
                timeout=20.0,
                check=lambda m: m.channel.id == ctx.channel.id and not m.author.bot and m.content.strip() == num,
            )
            await send_cv2(ctx, title="🏆 Winner!", description=f"{msg.author.mention} guessed **`{num}`**!", color=NEBULA_SUCCESS)
        except asyncio.TimeoutError:
            await send_cv2(ctx, title="⏰ Nobody Guessed It", description=f"The number was **`{num}`**.", color=NEBULA_WARNING)

    @commands.hybrid_command(name="quizparty", description="Host a quick multiple-choice quiz.")
    async def quizparty(self, ctx: commands.Context):
        await send_cv2(ctx, title="🧠 Quiz Party", description="Which HTTP status code means OK?\nA) `404`  B) `200`  C) `500`", color=NEBULA_INFO)

    @commands.hybrid_command(name="hotpotato", description="Pass the hot potato to a random member!")
    @commands.guild_only()
    async def hotpotato(self, ctx: commands.Context):
        members = [m for m in ctx.guild.members if not m.bot][:25] or [ctx.author]
        victim = random.choice(members)
        await send_cv2(ctx, title="🥔 Hot Potato!", description=f"💥 The potato exploded on {victim.mention}!", color=NEBULA_ERROR)

    @commands.hybrid_command(name="splitsteal", description="Play a quick Split or Steal dilemma!")
    async def splitsteal(self, ctx: commands.Context, choice: str = "split"):
        c = choice.lower().strip()
        bot_c = random.choice(["split", "steal"])
        await send_cv2(
            ctx,
            title="💰 Split or Steal",
            description=f"You chose **{c.upper()}** • Nebula chose **{bot_c.upper()}**!",
            color=NEBULA_GOLD,
        )

    @commands.hybrid_command(name="wordchain", description="Start a word chain with a starting word.")
    async def wordchain(self, ctx: commands.Context, word: str = "nebula"):
        await send_cv2(ctx, title="🔗 Word Chain", description=f"Current word: **`{word.lower()}`**\nNext word must start with **`{word[-1].upper()}`**!", color=NEBULA_PRIMARY)

    @commands.hybrid_command(name="blacktea", description="Start a BlackTea word prompt round.")
    async def blacktea(self, ctx: commands.Context):
        syl = random.choice(["ing", "sta", "pro", "com", "ter", "pre"])
        self.active_games[ctx.channel.id] = syl
        await send_cv2(ctx, title="🍵 BlackTea", description=f"Type a word containing **`{syl.upper()}`**!", color=NEBULA_GOLD)

    @commands.hybrid_command(name="blackteastop", description="Stop an active BlackTea game.")
    async def blackteastop(self, ctx: commands.Context):
        self.active_games.pop(ctx.channel.id, None)
        await send_cv2(ctx, title="🛑 BlackTea Stopped", description="Ended BlackTea round.", color=NEBULA_INFO)

    @commands.hybrid_command(name="rollgw", description="Roll a random winner from a number range.")
    async def rollgw(self, ctx: commands.Context, max_num: int = 100):
        val = random.randint(1, max(2, max_num))
        await send_cv2(ctx, title="🎟️ Giveaway Roll", description=f"Rolled **`#{val}`** out of `1..{max(2, max_num)}`!", color=NEBULA_GOLD)

    @commands.hybrid_command(name="drop", description="Drop a claimable Nebula reward in chat.")
    @commands.has_permissions(manage_messages=True)
    async def drop(self, ctx: commands.Context, prize: str = "100 Nebula Coins"):
        await send_cv2(ctx, title="🎁 Reward Drop!", description=f"**Prize:** {prize}\nFirst to type `claim` wins!", color=NEBULA_GOLD)
        try:
            msg = await self.bot.wait_for(
                "message",
                timeout=20.0,
                check=lambda m: m.channel.id == ctx.channel.id and not m.author.bot and m.content.lower().strip() == "claim",
            )
            await send_cv2(ctx, title="🎉 Drop Claimed!", description=f"{msg.author.mention} claimed **{prize}**!", color=NEBULA_SUCCESS)
        except asyncio.TimeoutError:
            await send_cv2(ctx, title="💨 Drop Expired", description="No one claimed the drop in time.", color=NEBULA_WARNING)

    @commands.hybrid_command(name="gamestop", description="Stop any active mini-game in this channel.")
    async def gamestop(self, ctx: commands.Context):
        self.active_games.pop(ctx.channel.id, None)
        await send_cv2(ctx, title="🛑 Games Cleared", description="All active channel mini-games stopped.", color=NEBULA_INFO)


async def setup(bot: commands.Bot):
    await bot.add_cog(GamesCog(bot))
