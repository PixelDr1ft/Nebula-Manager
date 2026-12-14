"""Nebula Manager — Pro Shop & Storefront Cog (Components V2)."""

from __future__ import annotations

import json
import secrets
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


class ShopCog(commands.Cog, name="Shop"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = get_db()

    def _get_settings(self, guild_id: int) -> dict:
        row = self.db.execute("SELECT * FROM shop_settings_pro WHERE guild_id=?", (guild_id,)).fetchone()
        if row is None:
            self.db.execute("INSERT INTO shop_settings_pro (guild_id) VALUES (?)", (guild_id,))
            self.db.commit()
            row = self.db.execute("SELECT * FROM shop_settings_pro WHERE guild_id=?", (guild_id,)).fetchone()
        return dict(row)

    @commands.hybrid_command(name="shop", aliases=["shoplist"], description="Browse all products in the server shop.")
    @commands.guild_only()
    async def shop(self, ctx: commands.Context):
        s = self._get_settings(ctx.guild.id)
        items = self.db.execute(
            "SELECT * FROM shop_items WHERE guild_id=? ORDER BY id ASC", (ctx.guild.id,)
        ).fetchall()
        if not items:
            return await send_cv2(
                ctx,
                title=f"🛒 {s['shop_name']}",
                description="No products listed yet. Admins can add items with `$shopadd`.",
                color=NEBULA_INFO,
            )
        pages = []
        for i in range(0, len(items), 6):
            lines = []
            for it in items[i : i + 6]:
                stock_len = len(json.loads(it["stock_json"] or "[]"))
                lines.append(
                    f"**`#{it['id']}` {it['name']}** — `${it['price']:.2f}` • `{it['category']}` (Stock: `{stock_len}`)\n"
                    f"-# {it['description'] or 'No description'}"
                )
            pages.append((f"🛒 {s['shop_name']}", "\n\n".join(lines)))
        view = NebulaPaginatedCV2View(
            ctx.author.id,
            pages,
            color=NEBULA_PRIMARY,
            thumbnail_url=ctx.guild.icon.url if ctx.guild.icon else None,
            footer_prefix=s["shop_name"],
        )
        await send_cv2(ctx, view=view)

    @commands.hybrid_command(name="shopadd", description="Admin: Add a product to the shop.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def shopadd(self, ctx: commands.Context, name: str, price: float, category: str = "General", *, description: str = ""):
        cur = self.db.execute(
            "INSERT INTO shop_items (guild_id, name, price, category, description, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (ctx.guild.id, name[:80], max(0.0, price), category[:40], description[:300], time.time()),
        )
        self.db.commit()
        await send_cv2(
            ctx,
            title="✅ Product Added",
            description=f"Added **{name}** (`#{cur.lastrowid}`) for `${price:.2f}` in `{category}`.",
            color=NEBULA_SUCCESS,
        )

    @commands.hybrid_command(name="shopedit", description="Admin: Edit a product's price or description.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def shopedit(self, ctx: commands.Context, item_id: int, price: float, *, description: str = ""):
        row = self.db.execute("SELECT * FROM shop_items WHERE guild_id=? AND id=?", (ctx.guild.id, item_id)).fetchone()
        if not row:
            return await send_cv2(ctx, title="Not Found", description=f"Item `#{item_id}` not found.", color=NEBULA_ERROR)
        new_desc = description[:300] if description else row["description"]
        self.db.execute(
            "UPDATE shop_items SET price=?, description=? WHERE guild_id=? AND id=?",
            (max(0.0, price), new_desc, ctx.guild.id, item_id),
        )
        self.db.commit()
        await send_cv2(ctx, title="✏️ Product Updated", description=f"Updated **{row['name']}** (`#{item_id}`) to `${price:.2f}`.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="shopremove", description="Admin: Remove a product from the shop.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def shopremove(self, ctx: commands.Context, item_id: int):
        cur = self.db.execute("DELETE FROM shop_items WHERE guild_id=? AND id=?", (ctx.guild.id, item_id))
        self.db.commit()
        if cur.rowcount == 0:
            return await send_cv2(ctx, title="Not Found", description=f"Item `#{item_id}` not found.", color=NEBULA_ERROR)
        await send_cv2(ctx, title="🗑️ Product Removed", description=f"Deleted item `#{item_id}`.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="shopsetup", description="View current shop configuration dashboard.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def shopsetup(self, ctx: commands.Context):
        s = self._get_settings(ctx.guild.id)
        await send_cv2(
            ctx,
            title=f"⚙️ {s['shop_name']} — Setup",
            fields=[
                ("Shop Name", s["shop_name"]),
                ("LTC Address", f"`{s['ltc_address'] or 'Not set'}`"),
                ("Deal Log", f"<#{s['deal_log_id']}>" if s["deal_log_id"] else "Not set"),
                ("Feedback Channel", f"<#{s['feedback_ch_id']}>" if s["feedback_ch_id"] else "Not set"),
            ],
            color=NEBULA_PRIMARY,
        )

    @commands.hybrid_command(name="shopstats", description="View shop sales and inventory statistics.")
    @commands.guild_only()
    async def shopstats(self, ctx: commands.Context):
        items = self.db.execute("SELECT COUNT(*) AS c FROM shop_items WHERE guild_id=?", (ctx.guild.id,)).fetchone()["c"]
        orders = self.db.execute("SELECT COUNT(*) AS c, COALESCE(SUM(amount), 0) AS rev FROM shop_orders_pro WHERE guild_id=?", (ctx.guild.id,)).fetchone()
        await send_cv2(
            ctx,
            title="📊 Shop Statistics",
            fields=[
                ("Listed Products", f"`{items}`"),
                ("Total Orders", f"`{orders['c']}`"),
                ("Total Volume", f"`${orders['rev']:.2f}`"),
            ],
            color=NEBULA_GOLD,
        )

    @commands.hybrid_command(name="shopname", description="Show the current shop name.")
    @commands.guild_only()
    async def shopname(self, ctx: commands.Context):
        s = self._get_settings(ctx.guild.id)
        await send_cv2(ctx, title="🏪 Shop Name", description=f"**{s['shop_name']}**", color=NEBULA_INFO)

    @commands.hybrid_command(name="setshopname", description="Admin: Set the shop name.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setshopname(self, ctx: commands.Context, *, name: str):
        self._get_settings(ctx.guild.id)
        self.db.execute("UPDATE shop_settings_pro SET shop_name=? WHERE guild_id=?", (name[:60], ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="✅ Shop Name Updated", description=f"Shop name is now **{name[:60]}**.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setshopltc", description="Admin: Set the shop Litecoin receiving address.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setshopltc(self, ctx: commands.Context, address: str):
        self._get_settings(ctx.guild.id)
        self.db.execute("UPDATE shop_settings_pro SET ltc_address=? WHERE guild_id=?", (address.strip(), ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="✅ Shop LTC Address Updated", description=f"`{address.strip()}`", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setdeallog", description="Admin: Set the shop deal log channel.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setdeallog(self, ctx: commands.Context, channel: discord.TextChannel):
        self._get_settings(ctx.guild.id)
        self.db.execute("UPDATE shop_settings_pro SET deal_log_id=? WHERE guild_id=?", (channel.id, ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="✅ Deal Log Set", description=f"Deals will log to {channel.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="setfeedbackchannel", description="Admin: Set the shop feedback channel.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setfeedbackchannel(self, ctx: commands.Context, channel: discord.TextChannel):
        self._get_settings(ctx.guild.id)
        self.db.execute("UPDATE shop_settings_pro SET feedback_ch_id=? WHERE guild_id=?", (channel.id, ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="✅ Feedback Channel Set", description=f"Feedback channel set to {channel.mention}.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="wishlist", description="View or toggle an item in your shop wishlist.")
    @commands.guild_only()
    async def wishlist(self, ctx: commands.Context, item_id: Optional[int] = None):
        if item_id is not None:
            item = self.db.execute("SELECT * FROM shop_items WHERE guild_id=? AND id=?", (ctx.guild.id, item_id)).fetchone()
            if not item:
                return await send_cv2(ctx, title="Not Found", description=f"Item `#{item_id}` does not exist.", color=NEBULA_ERROR)
            exists = self.db.execute(
                "SELECT 1 FROM shop_wishlist WHERE guild_id=? AND user_id=? AND item_id=?",
                (ctx.guild.id, ctx.author.id, item_id),
            ).fetchone()
            if exists:
                self.db.execute("DELETE FROM shop_wishlist WHERE guild_id=? AND user_id=? AND item_id=?", (ctx.guild.id, ctx.author.id, item_id))
                self.db.commit()
                return await send_cv2(ctx, title="💔 Removed from Wishlist", description=f"Removed **{item['name']}**.", color=NEBULA_WARNING)
            self.db.execute("INSERT INTO shop_wishlist (guild_id, user_id, item_id) VALUES (?, ?, ?)", (ctx.guild.id, ctx.author.id, item_id))
            self.db.commit()
            return await send_cv2(ctx, title="💖 Added to Wishlist", description=f"Saved **{item['name']}** (`${item['price']:.2f}`).", color=NEBULA_SUCCESS)

        rows = self.db.execute(
            "SELECT s.id, s.name, s.price FROM shop_wishlist w JOIN shop_items s ON w.item_id=s.id WHERE w.guild_id=? AND w.user_id=?",
            (ctx.guild.id, ctx.author.id),
        ).fetchall()
        if not rows:
            return await send_cv2(ctx, title="💖 Your Wishlist", description="Your wishlist is empty. Use `$wishlist <item_id>` to save items!", color=NEBULA_INFO)
        lines = [f"`#{r['id']}` **{r['name']}** — `${r['price']:.2f}`" for r in rows]
        await send_cv2(ctx, title="💖 Your Wishlist", description="\n".join(lines), color=NEBULA_PRIMARY)

    @commands.hybrid_command(name="cart", description="View or add an item to your shopping cart.")
    @commands.guild_only()
    async def cart(self, ctx: commands.Context, item_id: Optional[int] = None, qty: int = 1):
        if item_id is not None:
            item = self.db.execute("SELECT * FROM shop_items WHERE guild_id=? AND id=?", (ctx.guild.id, item_id)).fetchone()
            if not item:
                return await send_cv2(ctx, title="Not Found", description=f"Item `#{item_id}` not found.", color=NEBULA_ERROR)
            self.db.execute(
                "INSERT INTO shop_cart (guild_id, user_id, item_id, qty) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(guild_id, user_id, item_id) DO UPDATE SET qty=qty+excluded.qty",
                (ctx.guild.id, ctx.author.id, item_id, max(1, qty)),
            )
            self.db.commit()
            return await send_cv2(ctx, title="🛒 Added to Cart", description=f"Added `{max(1, qty)}x` **{item['name']}** to your cart.", color=NEBULA_SUCCESS)

        rows = self.db.execute(
            "SELECT s.id, s.name, s.price, c.qty FROM shop_cart c JOIN shop_items s ON c.item_id=s.id WHERE c.guild_id=? AND c.user_id=?",
            (ctx.guild.id, ctx.author.id),
        ).fetchall()
        if not rows:
            return await send_cv2(ctx, title="🛒 Your Cart", description="Your cart is empty.", color=NEBULA_INFO)
        total = sum(r["price"] * r["qty"] for r in rows)
        lines = [f"`#{r['id']}` **{r['name']}** × `{r['qty']}` — `${r['price'] * r['qty']:.2f}`" for r in rows]
        lines.append(f"\n**Total:** `${total:.2f}`")
        await send_cv2(ctx, title="🛒 Your Cart", description="\n".join(lines), color=NEBULA_PRIMARY)

    @commands.hybrid_command(name="buy", description="Place an order for a shop item by ID.")
    @commands.guild_only()
    async def buy(self, ctx: commands.Context, item_id: int, qty: int = 1):
        qty = max(1, qty)
        item = self.db.execute("SELECT * FROM shop_items WHERE guild_id=? AND id=?", (ctx.guild.id, item_id)).fetchone()
        if not item:
            return await send_cv2(ctx, title="Not Found", description=f"Item `#{item_id}` does not exist.", color=NEBULA_ERROR)
        amount = item["price"] * qty
        receipt_code = f"NEB-{secrets.token_hex(3).upper()}"
        cur = self.db.execute(
            "INSERT INTO shop_orders_pro (guild_id, user_id, item_name, amount, status, receipt_code, created_at) VALUES (?, ?, ?, ?, 'Pending', ?, ?)",
            (ctx.guild.id, ctx.author.id, f"{qty}x {item['name']}", amount, receipt_code, time.time()),
        )
        self.db.commit()
        await send_cv2(
            ctx,
            title=f"🧾 Order #{cur.lastrowid} Created",
            fields=[
                ("Item", f"`{qty}x` **{item['name']}**"),
                ("Total", f"`${amount:.2f}`"),
                ("Receipt Code", f"`{receipt_code}`"),
                ("Status", "⏳ Pending"),
            ],
            color=NEBULA_GOLD,
            footer="Use $track <order_id> or $receipt <code_or_id> anytime.",
        )

    @commands.hybrid_command(name="track", description="Track a shop order by order ID.")
    @commands.guild_only()
    async def track(self, ctx: commands.Context, order_id: int):
        r = self.db.execute("SELECT * FROM shop_orders_pro WHERE guild_id=? AND order_id=?", (ctx.guild.id, order_id)).fetchone()
        if not r:
            return await send_cv2(ctx, title="Order Not Found", description=f"Order `#{order_id}` was not found.", color=NEBULA_ERROR)
        await send_cv2(
            ctx,
            title=f"📦 Tracking Order #{r['order_id']}",
            fields=[
                ("Buyer", f"<@{r['user_id']}>"),
                ("Item", r["item_name"]),
                ("Amount", f"`${r['amount']:.2f}`"),
                ("Status", r["status"]),
                ("Receipt", f"`{r['receipt_code']}`"),
            ],
            color=NEBULA_INFO,
        )

    @commands.hybrid_command(name="receipt", description="View an order receipt by order ID or receipt code.")
    @commands.guild_only()
    async def receipt(self, ctx: commands.Context, identifier: str):
        if identifier.isdigit():
            r = self.db.execute("SELECT * FROM shop_orders_pro WHERE guild_id=? AND order_id=?", (ctx.guild.id, int(identifier))).fetchone()
        else:
            r = self.db.execute("SELECT * FROM shop_orders_pro WHERE guild_id=? AND receipt_code=?", (ctx.guild.id, identifier.upper())).fetchone()
        if not r:
            return await send_cv2(ctx, title="Receipt Not Found", description=f"No receipt matching `{identifier}`.", color=NEBULA_ERROR)
        await send_cv2(
            ctx,
            title=f"🧾 Official Receipt • {r['receipt_code']}",
            fields=[
                ("Order ID", f"`#{r['order_id']}`"),
                ("Customer", f"<@{r['user_id']}>"),
                ("Item", r["item_name"]),
                ("Total Paid", f"`${r['amount']:.2f}`"),
                ("Status", r["status"]),
            ],
            color=NEBULA_SUCCESS,
        )

    @commands.hybrid_command(name="coupon", description="Admin: Create a discount coupon code.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def coupon(self, ctx: commands.Context, code: str, discount_pct: int, max_uses: int = 50):
        pct = max(1, min(95, discount_pct))
        self.db.execute(
            "INSERT INTO shop_coupons (guild_id, code, discount_pct, max_uses, uses, active) VALUES (?, ?, ?, ?, 0, 1) "
            "ON CONFLICT(guild_id, code) DO UPDATE SET discount_pct=excluded.discount_pct, max_uses=excluded.max_uses, active=1",
            (ctx.guild.id, code.upper(), pct, max(1, max_uses)),
        )
        self.db.commit()
        await send_cv2(ctx, title="🎟️ Coupon Created", description=f"Code **`{code.upper()}`** gives `{pct}%` off (max `{max_uses}` uses).", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="redeem", description="Redeem a shop coupon code.")
    @commands.guild_only()
    async def redeem(self, ctx: commands.Context, code: str):
        r = self.db.execute(
            "SELECT * FROM shop_coupons WHERE guild_id=? AND code=? AND active=1",
            (ctx.guild.id, code.upper()),
        ).fetchone()
        if not r or r["uses"] >= r["max_uses"]:
            return await send_cv2(ctx, title="Invalid Coupon", description=f"Coupon `{code.upper()}` is invalid or expired.", color=NEBULA_ERROR)
        self.db.execute("UPDATE shop_coupons SET uses=uses+1 WHERE guild_id=? AND code=?", (ctx.guild.id, code.upper()))
        self.db.commit()
        await send_cv2(
            ctx,
            title="🎉 Coupon Redeemed!",
            description=f"Applied **`{r['code']}`** for **`{r['discount_pct']}%` OFF**! Mention this in your ticket.",
            color=NEBULA_SUCCESS,
        )

    @commands.hybrid_command(name="recentorders", description="View the 10 most recent shop orders.")
    @commands.guild_only()
    async def recentorders(self, ctx: commands.Context):
        rows = self.db.execute(
            "SELECT * FROM shop_orders_pro WHERE guild_id=? ORDER BY order_id DESC LIMIT 10",
            (ctx.guild.id,),
        ).fetchall()
        if not rows:
            return await send_cv2(ctx, title="📦 Recent Orders", description="No shop orders yet.", color=NEBULA_INFO)
        lines = [f"`#{r['order_id']}` <@{r['user_id']}> — **{r['item_name']}** (`${r['amount']:.2f}`) • `{r['status']}`" for r in rows]
        await send_cv2(ctx, title="📦 Recent Orders", description="\n".join(lines), color=NEBULA_PRIMARY)

    @commands.hybrid_command(name="payment", description="View accepted payment methods.")
    @commands.guild_only()
    async def payment(self, ctx: commands.Context):
        rows = self.db.execute("SELECT * FROM shop_payment_methods WHERE guild_id=?", (ctx.guild.id,)).fetchall()
        s = self._get_settings(ctx.guild.id)
        fields = [(r["name"], r["details"]) for r in rows]
        if s["ltc_address"] and not any(r["name"].lower() == "ltc" for r in rows):
            fields.append(("Litecoin (LTC)", f"`{s['ltc_address']}`"))
        if not fields:
            return await send_cv2(ctx, title="💳 Payment Methods", description="No payment methods configured yet.", color=NEBULA_INFO)
        await send_cv2(ctx, title="💳 Accepted Payment Methods", fields=fields, color=NEBULA_GOLD)

    @commands.hybrid_command(name="setpayment", description="Admin: Add or update a payment method.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def setpayment(self, ctx: commands.Context, name: str, *, details: str):
        self.db.execute(
            "INSERT INTO shop_payment_methods (guild_id, name, details) VALUES (?, ?, ?) "
            "ON CONFLICT(guild_id, name) DO UPDATE SET details=excluded.details",
            (ctx.guild.id, name[:40], details[:400]),
        )
        self.db.commit()
        await send_cv2(ctx, title="✅ Payment Method Saved", description=f"**{name}**: {details[:400]}", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="delpayment", description="Admin: Remove a payment method.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def delpayment(self, ctx: commands.Context, name: str):
        cur = self.db.execute("DELETE FROM shop_payment_methods WHERE guild_id=? AND lower(name)=lower(?)", (ctx.guild.id, name))
        self.db.commit()
        if cur.rowcount == 0:
            return await send_cv2(ctx, title="Not Found", description=f"Payment method `{name}` not found.", color=NEBULA_ERROR)
        await send_cv2(ctx, title="🗑️ Removed", description=f"Deleted payment method `{name}`.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="tos", description="View the server shop Terms of Service.")
    @commands.guild_only()
    async def tos(self, ctx: commands.Context):
        s = self._get_settings(ctx.guild.id)
        await send_cv2(ctx, title=f"📜 {s['shop_name']} — Terms of Service", description=s["tos_text"], color=NEBULA_INFO)

    @commands.hybrid_command(name="settos", description="Admin: Update the shop Terms of Service.")
    @commands.has_permissions(manage_guild=True)
    @commands.guild_only()
    async def settos(self, ctx: commands.Context, *, text: str):
        self._get_settings(ctx.guild.id)
        self.db.execute("UPDATE shop_settings_pro SET tos_text=? WHERE guild_id=?", (text[:1500], ctx.guild.id))
        self.db.commit()
        await send_cv2(ctx, title="✅ Terms Updated", description="Shop Terms of Service have been updated.", color=NEBULA_SUCCESS)

    @commands.hybrid_command(name="shopsupport", description="View shop support information.")
    @commands.guild_only()
    async def shopsupport(self, ctx: commands.Context):
        s = self._get_settings(ctx.guild.id)
        await send_cv2(ctx, title="🛟 Shop Support", description=s["support_text"], color=NEBULA_PRIMARY)


async def setup(bot: commands.Bot):
    await bot.add_cog(ShopCog(bot))
