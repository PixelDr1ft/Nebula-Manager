"""
Shared SQLite database helper for Nebula Manager modular cogs.
Shares the same moderation.sqlite3 database used by the core bot.
"""

from __future__ import annotations

import os
import sqlite3
import threading

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CWD_DB = os.path.abspath("moderation.sqlite3")
_SCRIPT_DB = os.path.join(_BASE_DIR, "moderation.sqlite3")
DB_PATH = _CWD_DB if os.path.isfile(_CWD_DB) else _SCRIPT_DB

_LOCK = threading.RLock()
_CONN: sqlite3.Connection | None = None


def get_db() -> sqlite3.Connection:
    global _CONN
    with _LOCK:
        if _CONN is None:
            _CONN = sqlite3.connect(DB_PATH, check_same_thread=False)
            _CONN.row_factory = sqlite3.Row
            _CONN.execute("PRAGMA journal_mode=WAL;")
            _init_tables(_CONN)
        return _CONN


def _init_tables(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS economy_users (
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            wallet INTEGER NOT NULL DEFAULT 0,
            bank INTEGER NOT NULL DEFAULT 0,
            last_daily REAL NOT NULL DEFAULT 0,
            last_work REAL NOT NULL DEFAULT 0,
            last_beg REAL NOT NULL DEFAULT 0,
            last_crime REAL NOT NULL DEFAULT 0,
            last_rob REAL NOT NULL DEFAULT 0,
            PRIMARY KEY (guild_id, user_id)
        );

        CREATE TABLE IF NOT EXISTS levels_users (
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            xp INTEGER NOT NULL DEFAULT 0,
            level INTEGER NOT NULL DEFAULT 0,
            messages INTEGER NOT NULL DEFAULT 0,
            last_xp_at REAL NOT NULL DEFAULT 0,
            PRIMARY KEY (guild_id, user_id)
        );

        CREATE TABLE IF NOT EXISTS shop_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            category TEXT NOT NULL DEFAULT 'General',
            stock_json TEXT NOT NULL DEFAULT '[]',
            created_at REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS shop_cart (
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            qty INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (guild_id, user_id, item_id)
        );

        CREATE TABLE IF NOT EXISTS shop_wishlist (
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            PRIMARY KEY (guild_id, user_id, item_id)
        );

        CREATE TABLE IF NOT EXISTS shop_coupons (
            guild_id INTEGER NOT NULL,
            code TEXT NOT NULL,
            discount_pct INTEGER NOT NULL,
            max_uses INTEGER NOT NULL DEFAULT 100,
            uses INTEGER NOT NULL DEFAULT 0,
            active INTEGER NOT NULL DEFAULT 1,
            PRIMARY KEY (guild_id, code)
        );

        CREATE TABLE IF NOT EXISTS shop_orders_pro (
            order_id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            amount REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            receipt_code TEXT NOT NULL,
            created_at REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS shop_payment_methods (
            guild_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            details TEXT NOT NULL,
            PRIMARY KEY (guild_id, name)
        );

        CREATE TABLE IF NOT EXISTS shop_settings_pro (
            guild_id INTEGER PRIMARY KEY,
            shop_name TEXT NOT NULL DEFAULT 'Nebula Shop',
            ltc_address TEXT NOT NULL DEFAULT '',
            deal_log_id INTEGER,
            feedback_ch_id INTEGER,
            tos_text TEXT NOT NULL DEFAULT 'All sales are final. Follow server rules.',
            support_text TEXT NOT NULL DEFAULT 'Open a ticket for support.'
        );

        CREATE TABLE IF NOT EXISTS vouches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            author_id INTEGER NOT NULL,
            target_id INTEGER NOT NULL,
            rating INTEGER NOT NULL DEFAULT 5,
            comment TEXT NOT NULL,
            created_at REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS vouch_settings (
            guild_id INTEGER PRIMARY KEY,
            channel_id INTEGER
        );

        CREATE TABLE IF NOT EXISTS trade_settings (
            guild_id INTEGER PRIMARY KEY,
            channel_id INTEGER,
            mercy_count INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS trade_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            user1_id INTEGER NOT NULL,
            user2_id INTEGER NOT NULL,
            details TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Completed',
            created_at REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS warnings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            moderator_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            created_at REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS automod_config (
            guild_id INTEGER PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 0,
            antispam INTEGER NOT NULL DEFAULT 0,
            antilink INTEGER NOT NULL DEFAULT 0,
            antiinvite INTEGER NOT NULL DEFAULT 0,
            badwords_json TEXT NOT NULL DEFAULT '[]'
        );

        CREATE TABLE IF NOT EXISTS welcomer_config (
            guild_id INTEGER PRIMARY KEY,
            welcome_ch INTEGER,
            leave_ch INTEGER,
            autorole_id INTEGER,
            welcome_msg TEXT NOT NULL DEFAULT 'Welcome {user} to **{server}**!',
            leave_msg TEXT NOT NULL DEFAULT '{user} left **{server}**.'
        );

        CREATE TABLE IF NOT EXISTS ticket_categories_pro (
            guild_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            channel_id INTEGER,
            role_id INTEGER,
            description TEXT NOT NULL DEFAULT '',
            PRIMARY KEY (guild_id, name)
        );

        CREATE TABLE IF NOT EXISTS ai_shop_stock (
            guild_id INTEGER NOT NULL,
            product TEXT NOT NULL,
            stock_json TEXT NOT NULL DEFAULT '[]',
            PRIMARY KEY (guild_id, product)
        );

        CREATE TABLE IF NOT EXISTS ai_shop_config (
            guild_id INTEGER PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 1,
            prompt TEXT NOT NULL DEFAULT 'You are Nebula AI Shop Assistant. Be concise and helpful.'
        );

        CREATE TABLE IF NOT EXISTS bot_logs_config (
            guild_id INTEGER PRIMARY KEY,
            channel_id INTEGER
        );
        """
    )
    conn.commit()
