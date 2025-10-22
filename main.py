#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Telegram Bot Marketplace - FINAL VERSION WITH WORKING ADMIN PANEL
Admin: 8066585080 (@Raonegamex7)
"""

import os
import sys
import time
import json
import sqlite3
import logging
import asyncio
import re
from datetime import datetime, timedelta
from typing import Optional, List
from collections import defaultdict

from aiogram import Bot, Dispatcher, executor, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardRemove
from aiogram.contrib.fsm_storage.memory import MemoryStorage
from aiogram.utils.exceptions import RetryAfter, TelegramAPIError, ChatNotFound, BotBlocked, MessageNotModified

# ==================== CONFIG ====================
API_TOKEN = "8091987743:AAEpSL2aUuX3zErkkjFCYZ2DTftqJMT8998"

ADMIN_ID = 8066585080
ADMIN_USERNAME = "@Raonegamex7"
ADMIN_IDS = [ADMIN_ID]

VOUCH_CHANNEL = "https://t.me/bot_kunu"
CHANNEL_LINK = "https://t.me/botraone"
BOT_USERNAME = "IRakkunbot"

DB_FILE = "database.db"
PRODUCTS_FILE = "products.json"
USERS_FILE = "users.json"
STATS_FILE = "stats.json"
BACKUP_DIR = "backups"

MAX_REQUESTS_PER_DAY = 3
MAX_GALLERY_IMAGES = 10
COOLDOWN_SECONDS = 0.1
REFERRAL_REWARD_LIMIT = 5
MAX_MESSAGE_LENGTH = 3900

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

bot = Bot(token=API_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(bot, storage=storage)

# ==================== STATE ====================
request_states = {}
admin_states = {}
pending_search = {}
pending_review = {}
pending_admin_input = {}  # Add this for admin input handling
_last_msg_ts = {}
_request_counts = defaultdict(lambda: {"count": 0, "reset_time": time.time()})

# ==================== STRINGS ====================
STRINGS = {
    "en": {
        "welcome": "🤖 Welcome to Bot Marketplace!\n\nBrowse Telegram bots, Instagram bots, websites and more.\n\n✨ Custom bots also available!",
        "menu_main": "🏠 Main Menu",
        "menu_help": "Need help?\n\nContact: {admin}",
        "choose_category": "📂 Select a category:",
        "ask_search": "🔍 Search\n\nType keywords:",
        "product_not_found": "❌ Bot not found.",
        "no_results": "😕 No results for: {kw}",
        "results_for": "🔍 Results: {kw}\n\n",
        "btn_browse": "📂 Browse",
        "btn_search": "🔍 Search",
        "btn_saved": "💾 Saved",
        "btn_wishlist": "💝 Wishlist",
        "btn_trending": "🔥 Trending",
        "btn_help": "❓ Help",
        "btn_request": "📝 Request",
        "btn_gallery": "🖼️ Gallery",
        "btn_demo": "▶️ Demo",
        "btn_back": "◀️ Back",
        "btn_save": "💾 Save",
        "btn_unsave": "❌ Unsave",
        "btn_wishlist_add": "💝 Wishlist",
        "btn_wishlist_remove": "❌ Remove from Wishlist",
        "btn_lang": "🌐 Language",
        "btn_referral": "🎁 Invite Friends",
        "gallery_title": "🖼️ {title} Gallery",
        "no_images": "No images.",
        "not_found": "Not found.",
        "request_limit": "⚠️ Daily limit reached!\n\nYou can send {limit} requests per day.\nTry again tomorrow.",
        "request_step1": "📝 Step 1/2: Requirements\n\nDescribe what you need:",
        "request_step2": "💰 Step 2/2: Budget\n\nYour budget:\n\nExamples: 5000, 5k-10k, flexible",
        "request_thanks": "✅ Submitted!\n\nAdmin will contact you soon.\n\n{admin}",
        "review_prompt": "⭐ Rate this bot (1-5 stars):\n\nSend a number from 1 to 5",
        "review_thanks": "✅ Thanks for your review!",
        "referral_text": "🎁 Invite Friends & Get Rewards!\n\n👥 Invited: {count}/{limit}\n🔗 Your link:\n{link}\n\nShare with friends!",
        "admin_panel": "👑 Admin Panel",
        "not_admin": "⛔ Admin only.",
        "lead_updated": "✅ Lead #{lid} → {status}",
        "broadcast_sent": "📣 Sent to {n} users.",
        "broadcast_started": "📣 Broadcasting...",
        "saved_item": "💾 Saved for later!",
        "unsaved_item": "✅ Removed from saved.",
        "wishlist_added": "💝 Added to wishlist!",
        "wishlist_removed": "✅ Removed from wishlist.",
        "no_saved": "No saved items!",
        "no_wishlist": "No wishlist items!",
        "lang_switched": "✅ Language changed!",
        "trending_title": "🔥 Trending Bots",
    },
    "hi": {
        "welcome": "🤖 Bot Marketplace mein swagat!\n\nTelegram bots, Instagram bots, websites aur bahut kuch.\n\n✨ Custom bots bhi available!",
        "menu_main": "🏠 Main Menu",
        "menu_help": "Madad chahiye?\n\nContact: {admin}",
        "choose_category": "📂 Category chune:",
        "ask_search": "🔍 Search\n\nKeywords likhe:",
        "product_not_found": "❌ Bot nahi mila.",
        "no_results": "😕 Kuch nahi mila: {kw}",
        "results_for": "🔍 Results: {kw}\n\n",
        "btn_browse": "📂 Browse",
        "btn_search": "🔍 Search",
        "btn_saved": "💾 Saved",
        "btn_wishlist": "💝 Wishlist",
        "btn_trending": "🔥 Trending",
        "btn_help": "❓ Help",
        "btn_request": "📝 Request",
        "btn_gallery": "🖼️ Gallery",
        "btn_demo": "▶️ Demo",
        "btn_back": "◀️ Back",
        "btn_save": "💾 Save",
        "btn_unsave": "❌ Unsave",
        "btn_wishlist_add": "💝 Wishlist",
        "btn_wishlist_remove": "❌ Wishlist se hatao",
        "btn_lang": "🌐 भाषा",
        "btn_referral": "🎁 Dost Bulao",
        "gallery_title": "🖼️ {title} Gallery",
        "no_images": "Images nahi.",
        "not_found": "Nahi mila.",
        "request_limit": "⚠️ Daily limit khatam!\n\n{limit} requests per day allowed.\nKal try karo.",
        "request_step1": "📝 Step 1/2: Requirements\n\nKya chahiye:",
        "request_step2": "💰 Step 2/2: Budget\n\nBudget:\n\nExamples: 5000, 5k-10k, flexible",
        "request_thanks": "✅ Submit ho gaya!\n\nAdmin contact karenge.\n\n{admin}",
        "review_prompt": "⭐ Bot ko rate karo (1-5 stars):\n\n1 se 5 tak number bhejo",
        "review_thanks": "✅ Review ke liye thanks!",
        "referral_text": "🎁 Dost Bulao & Inam Pao!\n\n👥 Bulaya: {count}/{limit}\n🔗 Aapka link:\n{link}\n\nDosto ko share karo!",
        "admin_panel": "👑 Admin Panel",
        "not_admin": "⛔ Sirf admin.",
        "lead_updated": "✅ Lead #{lid} → {status}",
        "broadcast_sent": "📣 {n} users ko bheja.",
        "broadcast_started": "📣 Broadcast...",
        "saved_item": "💾 Save ho gaya!",
        "unsaved_item": "✅ Saved se hataya.",
        "wishlist_added": "💝 Wishlist me add!",
        "wishlist_removed": "✅ Wishlist se hataya.",
        "no_saved": "Koi saved nahi!",
        "no_wishlist": "Koi wishlist nahi!",
        "lang_switched": "✅ Bhasha badal gayi!",
        "trending_title": "🔥 Trending Bots",
    }
}

# ==================== HELPERS ====================
def escape_markdown(text: str) -> str:
    if not text:
        return ''
    return re.sub(r'[*_`\[\]]', '', str(text))

def split_message(text: str, max_length: int = MAX_MESSAGE_LENGTH) -> List[str]:
    if len(text) <= max_length:
        return [text]
    parts = []
    while text:
        if len(text) <= max_length:
            parts.append(text)
            break
        split_pos = text.rfind('\n', 0, max_length)
        if split_pos == -1:
            split_pos = max_length
        parts.append(text[:split_pos])
        text = text[split_pos:].lstrip()
    return parts

def ensure_files():
    try:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        if not os.path.exists(PRODUCTS_FILE):
            with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
                json.dump({"categories": [
                    {"slug": "telegram", "name": "Telegram Bots", "bots": []},
                    {"slug": "instagram", "name": "Instagram Bots", "bots": []},
                    {"slug": "websites", "name": "Websites & Apps", "bots": []},
                    {"slug": "courses", "name": "Courses", "bots": []},
                    {"slug": "services", "name": "Services", "bots": []}
                ]}, f, indent=2)
        if not os.path.exists(USERS_FILE):
            with open(USERS_FILE, "w", encoding="utf-8") as f:
                json.dump({"users": {}}, f, indent=2)
        if not os.path.exists(STATS_FILE):
            with open(STATS_FILE, "w", encoding="utf-8") as f:
                json.dump({"starts": 0, "searches": 0, "requests": 0, "bot_views": {}, "reviews": {}}, f, indent=2)
    except Exception as e:
        logger.error(f"ensure_files error: {e}")

def load_products():
    try:
        with open(PRODUCTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"load_products error: {e}")
        return {"categories": []}

def save_products(data):
    try:
        with open(PRODUCTS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"save_products error: {e}")

def load_users():
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"load_users error: {e}")
        return {"users": {}}

def save_users(data):
    try:
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"save_users error: {e}")

def load_stats():
    try:
        with open(STATS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"load_stats error: {e}")
        return {"starts": 0, "searches": 0, "requests": 0, "bot_views": {}, "reviews": {}}

def save_stats(data):
    try:
        with open(STATS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.error(f"save_stats error: {e}")

def get_stat(key):
    try:
        return load_stats().get(key, 0)
    except:
        return 0

def incr_stat(key, amount=1):
    try:
        stats = load_stats()
        stats[key] = stats.get(key, 0) + amount
        save_stats(stats)
    except Exception as e:
        logger.error(f"incr_stat error: {e}")

def incr_bot_view(bot_id):
    try:
        stats = load_stats()
        stats.setdefault("bot_views", {})[bot_id] = stats.get("bot_views", {}).get(bot_id, 0) + 1
        save_stats(stats)
    except Exception as e:
        logger.error(f"incr_bot_view error: {e}")

def track_interest(user_id, category, weight=1):
    try:
        users = load_users()
        uid_str = str(user_id)
        users["users"].setdefault(uid_str, {}).setdefault("interest_scores", {})
        users["users"][uid_str]["interest_scores"][category] = \
            users["users"][uid_str]["interest_scores"].get(category, 0) + weight
        save_users(users)
    except Exception as e:
        logger.error(f"track_interest error: {e}")

def top_bots(limit=10):
    try:
        stats = load_stats()
        bv = stats.get("bot_views", {})
        return sorted(bv.items(), key=lambda x: x[1], reverse=True)[:limit]
    except Exception as e:
        logger.error(f"top_bots error: {e}")
        return []

def get_bot_rating(bot_id):
    try:
        stats = load_stats()
        reviews = stats.get("reviews", {}).get(bot_id, [])
        if not reviews:
            return 0.0
        return round(sum(reviews) / len(reviews), 1)
    except:
        return 0.0

def get_review_count(bot_id):
    try:
        stats = load_stats()
        reviews = stats.get("reviews", {}).get(bot_id, [])
        return len(reviews)
    except:
        return 0

def add_review(bot_id, rating):
    try:
        stats = load_stats()
        stats.setdefault("reviews", {}).setdefault(bot_id, []).append(rating)
        save_stats(stats)
    except Exception as e:
        logger.error(f"add_review error: {e}")

def is_admin(user_id):
    return user_id in ADMIN_IDS

def get_lang(user_id):
    try:
        users = load_users()
        return users.get("users", {}).get(str(user_id), {}).get("lang", "en")
    except:
        return "en"

def set_lang(user_id, lang):
    try:
        users = load_users()
        users["users"].setdefault(str(user_id), {})["lang"] = lang
        save_users(users)
    except Exception as e:
        logger.error(f"set_lang error: {e}")

def t(user_id, key, **kwargs):
    try:
        lang = get_lang(user_id)
        text = STRINGS.get(lang, STRINGS["en"]).get(key, key)
        if "{admin}" in text:
            kwargs.setdefault("admin", ADMIN_USERNAME)
        if "{limit}" in text:
            kwargs.setdefault("limit", MAX_REQUESTS_PER_DAY)
        return text.format(**kwargs) if kwargs else text
    except Exception as e:
        logger.error(f"t error: {e}")
        return key

def register_user(user, referrer_id=None):
    try:
        users = load_users()
        uid_str = str(user.id)
        if uid_str not in users["users"]:
            users["users"][uid_str] = {
                "id": user.id,
                "username": user.username or "",
                "first_name": user.first_name or "",
                "lang": "en",
                "joined_at": datetime.utcnow().isoformat(),
                "views": [],
                "saved": [],
                "wishlist": [],
                "interest_scores": {},
                "is_blocked": False,
                "recent_views": [],
                "referrer": referrer_id,
                "referral_count": 0,
                "request_dates": []
            }
            if referrer_id and str(referrer_id) in users["users"]:
                users["users"][str(referrer_id)]["referral_count"] = \
                    users["users"][str(referrer_id)].get("referral_count", 0) + 1
        else:
            users["users"][uid_str].update({"username": user.username or "", "first_name": user.first_name or ""})
        users["users"][uid_str]["seen_at"] = datetime.utcnow().isoformat()
        save_users(users)
    except Exception as e:
        logger.error(f"register_user error: {e}")

def add_recent_view(user_id, bot_id):
    try:
        users = load_users()
        uid_str = str(user_id)
        recent = users["users"].setdefault(uid_str, {}).setdefault("recent_views", [])
        if bot_id in recent:
            recent.remove(bot_id)
        recent.insert(0, bot_id)
        users["users"][uid_str]["recent_views"] = recent[:10]
        save_users(users)
    except Exception as e:
        logger.error(f"add_recent_view error: {e}")

def can_request_today(user_id):
    try:
        users = load_users()
        uid_str = str(user_id)
        request_dates = users["users"].get(uid_str, {}).get("request_dates", [])
        today = datetime.now().date().isoformat()
        today_count = sum(1 for d in request_dates if d == today)
        return today_count < MAX_REQUESTS_PER_DAY
    except:
        return True

def add_request_date(user_id):
    try:
        users = load_users()
        uid_str = str(user_id)
        users["users"].setdefault(uid_str, {}).setdefault("request_dates", []).append(
            datetime.now().date().isoformat()
        )
        save_users(users)
    except Exception as e:
        logger.error(f"add_request_date error: {e}")

def is_user_blocked(user_id):
    try:
        users = load_users()
        return users.get("users", {}).get(str(user_id), {}).get("is_blocked", False)
    except:
        return False

def block_user(user_id):
    try:
        users = load_users()
        if str(user_id) in users["users"]:
            users["users"][str(user_id)]["is_blocked"] = True
            save_users(users)
    except Exception as e:
        logger.error(f"block_user error: {e}")

def unblock_user(user_id):
    try:
        users = load_users()
        if str(user_id) in users["users"]:
            users["users"][str(user_id)]["is_blocked"] = False
            save_users(users)
    except Exception as e:
        logger.error(f"unblock_user error: {e}")

async def notify_admin(text, reply_markup=None):
    try:
        parts = split_message(text)
        for i, part in enumerate(parts):
            markup = reply_markup if i == len(parts) - 1 else None
            await bot.send_message(ADMIN_ID, part, reply_markup=markup, disable_web_page_preview=True)
            if i < len(parts) - 1:
                await asyncio.sleep(0.5)
    except Exception as e:
        logger.error(f"notify_admin error: {e}")

def backup_database():
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(BACKUP_DIR, f"db_{timestamp}.db")
        if os.path.exists(DB_FILE):
            import shutil
            shutil.copy2(DB_FILE, backup_path)
            return backup_path
        return None
    except Exception as e:
        logger.error(f"backup_database error: {e}")
        return None

def get_bot_by_id(bot_id):
    try:
        data = load_products()
        for cat in data.get("categories", []):
            for b in cat.get("bots", []):
                if b["id"] == bot_id:
                    b["_category"] = cat["slug"]
                    b["_category_name"] = cat["name"]
                    return b
        return None
    except Exception as e:
        logger.error(f"get_bot_by_id error: {e}")
        return None

def get_referral_link(user_id):
    return f"https://t.me/{BOT_USERNAME}?start=ref_{user_id}"

def get_referral_count(user_id):
    try:
        users = load_users()
        return users["users"].get(str(user_id), {}).get("referral_count", 0)
    except:
        return 0

def get_category_count(category_slug):
    try:
        data = load_products()
        for cat in data.get("categories", []):
            if cat["slug"] == category_slug:
                return len(cat.get("bots", []))
        return 0
    except:
        return 0

# ==================== ADMIN HELPER FUNCTIONS ====================

def add_product(category_slug, product_data):
    try:
        data = load_products()
        for cat in data.get("categories", []):
            if cat["slug"] == category_slug:
                # Generate unique ID
                import uuid
                product_data["id"] = str(uuid.uuid4())[:8]
                cat.setdefault("bots", []).append(product_data)
                save_products(data)
                return product_data["id"]
        return None
    except Exception as e:
        logger.error(f"add_product: {e}")
        return None

def update_product(product_id, field, value):
    try:
        data = load_products()
        for cat in data.get("categories", []):
            for bot in cat.get("bots", []):
                if bot["id"] == product_id:
                    if field == "tags" and isinstance(value, str):
                        value = [tag.strip() for tag in value.split(",") if tag.strip()]
                    bot[field] = value
                    save_products(data)
                    return True
        return False
    except Exception as e:
        logger.error(f"update_product: {e}")
        return False

def delete_product(product_id):
    try:
        data = load_products()
        for cat in data.get("categories", []):
            for i, bot in enumerate(cat.get("bots", [])):
                if bot["id"] == product_id:
                    del cat["bots"][i]
                    save_products(data)
                    return True
        return False
    except Exception as e:
        logger.error(f"delete_product: {e}")
        return False

# ==================== DATABASE ====================
def init_db():
    
    try:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()

        # LEADS
        cur.execute("""CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER,
            username    TEXT,
            first_name  TEXT,
            bot_id      TEXT,
            requirements TEXT,
            budget_text TEXT,
            status      TEXT DEFAULT 'new',
            notes       TEXT,
            created_at  TEXT,
            updated_at  TEXT
        )""")

        # ANALYTICS
        cur.execute("""CREATE TABLE IF NOT EXISTS analytics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT,
            user_id    INTEGER,
            bot_id     TEXT,
            category   TEXT,
            timestamp  TEXT,
            metadata   TEXT
        )""")
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"init_db error: {e}")

def save_lead(user, bot_id, requirements, budget_text):
    try:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("""INSERT INTO leads (user_id, username, first_name, bot_id, requirements,
            budget_text, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'new', ?)""",
            (user.id, user.username or "", user.first_name or "", bot_id, requirements,
             budget_text, datetime.utcnow().isoformat()))
        lead_id = cur.lastrowid
        conn.commit()
        conn.close()
        log_analytics("lead_created", user.id, bot_id)
        incr_stat("requests", 1)
        return lead_id
    except Exception as e:
        logger.error(f"save_lead error: {e}")
        return None

def update_lead_status(lead_id, status):
    try:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("UPDATE leads SET status = ?, updated_at = ? WHERE id = ?",
                    (status, datetime.utcnow().isoformat(), lead_id))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"update_lead_status error: {e}")

def log_analytics(event_type, user_id=None, bot_id=None, category=None, metadata=None):
    try:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("""INSERT INTO analytics (event_type, user_id, bot_id, category, timestamp, metadata)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (event_type, user_id, bot_id, category, datetime.utcnow().isoformat(),
             json.dumps(metadata) if metadata else None))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"log_analytics error: {e}")

def get_conversion_rate():
    try:
        stats = load_stats()
        views = sum(stats.get("bot_views", {}).values())
        requests = stats.get("requests", 0)
        return (requests / views * 100) if views > 0 else 0.0
    except:
        return 0.0

def cleanup_old_leads():
    try:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        thirty_days_ago = (datetime.now() - timedelta(days=30)).isoformat()
        cur.execute("DELETE FROM leads WHERE status = 'lost' AND created_at < ?", (thirty_days_ago,))
        deleted_count = cur.rowcount
        conn.commit()
        conn.close()
        logger.info(f"Cleaned up {deleted_count} old leads")
        return deleted_count
    except Exception as e:
        logger.error(f"cleanup_old_leads error: {e}")
        return 0

def get_leads():
    try:
        conn = sqlite3.connect(DB_FILE)
        cur = conn.cursor()
        cur.execute("SELECT * FROM leads ORDER BY created_at DESC LIMIT 50")
        leads = cur.fetchall()
        conn.close()
        return leads
    except Exception as e:
        logger.error(f"get_leads error: {e}")
        return []

# ==================== KEYBOARDS ====================
def main_menu_kb(uid):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton(t(uid, "btn_browse"), callback_data="menu:browse"),
        InlineKeyboardButton(t(uid, "btn_search"), callback_data="menu:search")
    )
    kb.add(
        InlineKeyboardButton(t(uid, "btn_trending"), callback_data="menu:trending"),
        InlineKeyboardButton(t(uid, "btn_saved"), callback_data="saved:list")
    )
    kb.add(
        InlineKeyboardButton(t(uid, "btn_wishlist"), callback_data="wishlist:list"),
        InlineKeyboardButton(t(uid, "btn_help"), callback_data="menu:help")
    )
    kb.add(
        InlineKeyboardButton(t(uid, "btn_referral"), callback_data="menu:referral")
    )
    kb.add(
        InlineKeyboardButton("📢 Channel", url=CHANNEL_LINK),
        InlineKeyboardButton("⭐ Vouch", url=VOUCH_CHANNEL)
    )
    kb.add(InlineKeyboardButton(t(uid, "btn_lang"), callback_data="menu:lang"))
    return kb

def categories_kb(uid):
    data = load_products()
    kb = InlineKeyboardMarkup(row_width=2)
    for cat in data.get("categories", []):
        count = get_category_count(cat["slug"])
        cat_name = f"{cat.get('name', cat.get('slug'))} ({count})"
        kb.insert(InlineKeyboardButton(cat_name, callback_data=f"cat:{cat['slug']}"))
    kb.add(InlineKeyboardButton(t(uid, "btn_back"), callback_data="menu:back"))
    return kb

def bots_list_kb(category_slug, page=0, uid=None):
    data = load_products()
    kb = InlineKeyboardMarkup(row_width=1)
    cat_bots = []
    for cat in data.get("categories", []):
        if cat.get("slug") == category_slug:
            cat_bots = cat.get("bots", [])
            break
    per_page = 8
    start = page * per_page
    end = start + per_page
    page_bots = cat_bots[start:end]
    for bot_item in page_bots:
        title = bot_item.get('title', bot_item['id'])
        status = bot_item.get('status', 'available')
        if status == 'sold':
            title = f"🔴 {title}"
        elif status == 'coming_soon':
            title = f"🔜 {title}"
        kb.add(InlineKeyboardButton(title, callback_data=f"bot:{bot_item['id']}"))
    nav_btns = []
    if page > 0:
        nav_btns.append(InlineKeyboardButton("◀️", callback_data=f"catnav:{category_slug}:{page-1}"))
    if end < len(cat_bots):
        nav_btns.append(InlineKeyboardButton("▶️", callback_data=f"catnav:{category_slug}:{page+1}"))
    if nav_btns:
        kb.row(*nav_btns)
    kb.add(InlineKeyboardButton(t(uid, "btn_back"), callback_data="menu:browse"))
    return kb

def product_detail_kb(product, uid):
    kb = InlineKeyboardMarkup(row_width=2)
    if product.get('status') != 'sold':
        kb.add(InlineKeyboardButton(t(uid, "btn_request"), callback_data=f"request:start:{product['id']}"))
    if product.get("gallery") and len(product.get("gallery", [])) > 0:
        kb.insert(InlineKeyboardButton(t(uid, "btn_gallery"), callback_data=f"gallery:{product['id']}"))
    if product.get("demo"):
        kb.insert(InlineKeyboardButton(t(uid, "btn_demo"), url=product["demo"]))
    kb.add(
        InlineKeyboardButton("📤 Share", callback_data=f"share:{product['id']}"),
        InlineKeyboardButton("⭐ Rate", callback_data=f"review:{product['id']}")
    )
    users = load_users()
    saved_list = users.get("users", {}).get(str(uid), {}).get("saved", [])
    wishlist = users.get("users", {}).get(str(uid), {}).get("wishlist", [])
    row_btns = []
    if product["id"] in saved_list:
        row_btns.append(InlineKeyboardButton(t(uid, "btn_unsave"), callback_data=f"unsave:{product['id']}"))
    else:
        row_btns.append(InlineKeyboardButton(t(uid, "btn_save"), callback_data=f"save:{product['id']}"))
    if product["id"] in wishlist:
        row_btns.append(InlineKeyboardButton(t(uid, "btn_wishlist_remove"), callback_data=f"unwish:{product['id']}"))
    else:
        row_btns.append(InlineKeyboardButton(t(uid, "btn_wishlist_add"), callback_data=f"wish:{product['id']}"))
    kb.row(*row_btns)
    category = product.get("_category", "telegram")
    kb.add(InlineKeyboardButton(t(uid, "btn_back"), callback_data=f"cat:{category}"))
    return kb

def admin_panel_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("➕ Add Bot", callback_data="admin:addbot"),
        InlineKeyboardButton("✏️ Manage Bots", callback_data="admin:managebots")
    )
    kb.add(
        InlineKeyboardButton("📂 Categories", callback_data="admin:categories"),
        InlineKeyboardButton("👥 Users", callback_data="admin:users")
    )
    kb.add(
        InlineKeyboardButton("📊 Stats", callback_data="admin:stats"),
        InlineKeyboardButton("📋 Leads", callback_data="admin:leads")
    )
    kb.add(
        InlineKeyboardButton("📣 Broadcast", callback_data="admin:broadcast"),
        InlineKeyboardButton("📥 Export", callback_data="admin:export")
    )
    kb.add(
        InlineKeyboardButton("💾 Backup", callback_data="admin:backup"),
        InlineKeyboardButton("🧹 Cleanup", callback_data="admin:cleanup")
    )
    kb.add(InlineKeyboardButton("🔄 Refresh", callback_data="admin:panel"))
    return kb

def admin_categories_kb():
    data = load_products()
    kb = InlineKeyboardMarkup(row_width=1)
    for cat in data.get("categories", []):
        count = get_category_count(cat["slug"])
        kb.add(InlineKeyboardButton(
            f"📂 {cat['name']} ({count})",
            callback_data=f"admin:catdetail:{cat['slug']}"
        ))
    kb.add(
        InlineKeyboardButton("➕ Add Category", callback_data="admin:addcat"),
        InlineKeyboardButton("◀️ Back", callback_data="admin:panel")
    )
    return kb

def admin_users_kb(page=0):
    users_data = load_users().get("users", {})
    all_users = list(users_data.items())
    kb = InlineKeyboardMarkup(row_width=1)
    per_page = 10
    start = page * per_page
    end = start + per_page
    page_users = all_users[start:end]
    for uid, udata in page_users:
        username = udata.get('username', 'No username')
        blocked = "🚫" if udata.get('is_blocked') else "✅"
        ref_count = udata.get('referral_count', 0)
        kb.add(InlineKeyboardButton(
            f"{blocked} {username} ({uid}) 🎁{ref_count}",
            callback_data=f"admin:userdetail:{uid}"
        ))
    nav_btns = []
    if page > 0:
        nav_btns.append(InlineKeyboardButton("◀️", callback_data=f"admin:users:{page-1}"))
    if end < len(all_users):
        nav_btns.append(InlineKeyboardButton("▶️", callback_data=f"admin:users:{page+1}"))
    if nav_btns:
        kb.row(*nav_btns)
    kb.add(InlineKeyboardButton("◀️ Back", callback_data="admin:panel"))
    return kb

def admin_user_actions_kb(user_id):
    users_data = load_users()
    is_blocked = users_data.get("users", {}).get(str(user_id), {}).get("is_blocked", False)
    kb = InlineKeyboardMarkup(row_width=2)
    if is_blocked:
        kb.add(InlineKeyboardButton("✅ Unblock", callback_data=f"admin:unblock:{user_id}"))
    else:
        kb.add(InlineKeyboardButton("🚫 Block", callback_data=f"admin:block:{user_id}"))
    kb.add(InlineKeyboardButton("◀️ Back", callback_data="admin:users"))
    return kb

def admin_select_category_kb():
    data = load_products()
    kb = InlineKeyboardMarkup(row_width=2)
    for cat in data.get("categories", []):
        kb.add(InlineKeyboardButton(cat["name"], callback_data=f"admin:addtocat:{cat['slug']}"))
    kb.add(InlineKeyboardButton("❌ Cancel", callback_data="admin:panel"))
    return kb

def admin_manage_bots_kb(page=0):
    data = load_products()
    all_bots = []
    for cat in data.get("categories", []):
        for bot_item in cat.get("bots", []):
            all_bots.append((bot_item, cat["slug"], cat["name"]))
    kb = InlineKeyboardMarkup(row_width=1)
    per_page = 10
    start = page * per_page
    end = start + per_page
    page_bots = all_bots[start:end]
    for bot_item, cat_slug, cat_name in page_bots:
        kb.add(InlineKeyboardButton(
            f"✏️ {bot_item.get('title')} ({cat_name})",
            callback_data=f"admin:editbot:{bot_item['id']}"
        ))
    nav_btns = []
    if page > 0:
        nav_btns.append(InlineKeyboardButton("◀️", callback_data=f"admin:managebots:{page-1}"))
    if end < len(all_bots):
        nav_btns.append(InlineKeyboardButton("▶️", callback_data=f"admin:managebots:{page+1}"))
    if nav_btns:
        kb.row(*nav_btns)
    kb.add(InlineKeyboardButton("◀️ Back", callback_data="admin:panel"))
    return kb

def admin_edit_bot_kb(bot_id):
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("📝 Title", callback_data=f"admin:editfield:{bot_id}:title"),
        InlineKeyboardButton("📄 Desc", callback_data=f"admin:editfield:{bot_id}:description")
    )
    kb.add(
        InlineKeyboardButton("🖼️ Photo", callback_data=f"admin:editfield:{bot_id}:photo"),
        InlineKeyboardButton("🏷 Tags", callback_data=f"admin:editfield:{bot_id}:tags")
    )
    kb.add(
        InlineKeyboardButton("🔗 Demo", callback_data=f"admin:editfield:{bot_id}:demo"),
        InlineKeyboardButton("📊 Status", callback_data=f"admin:editfield:{bot_id}:status")
    )
    kb.add(InlineKeyboardButton("🗑️ Delete", callback_data=f"admin:deletebot:{bot_id}"))
    kb.add(InlineKeyboardButton("◀️ Back", callback_data="admin:managebots"))
    return kb

def admin_leads_kb(page=0):
    leads = get_leads()
    kb = InlineKeyboardMarkup(row_width=1)
    per_page = 10
    start = page * per_page
    end = start + per_page
    page_leads = leads[start:end]
    
    for lead in page_leads:
        lid, user_id, username, first_name, bot_id, requirements, budget_text, status, notes, created_at, updated_at = lead
        status_emoji = {"new": "🆕", "contacted": "📞", "won": "✅", "lost": "❌"}
        display_text = f"{status_emoji.get(status, '🔄')} #{lid} - {username or first_name} - {bot_id[:8]}"
        kb.add(InlineKeyboardButton(display_text, callback_data=f"admin:leaddetail:{lid}"))
    
    nav_btns = []
    if page > 0:
        nav_btns.append(InlineKeyboardButton("◀️", callback_data=f"admin:leads:{page-1}"))
    if end < len(leads):
        nav_btns.append(InlineKeyboardButton("▶️", callback_data=f"admin:leads:{page+1}"))
    if nav_btns:
        kb.row(*nav_btns)
    kb.add(InlineKeyboardButton("◀️ Back", callback_data="admin:panel"))
    return kb

def lead_action_kb(lead_id):
    kb = InlineKeyboardMarkup(row_width=3)
    kb.add(
        InlineKeyboardButton("📞", callback_data=f"leadstatus:{lead_id}:contacted"),
        InlineKeyboardButton("✅", callback_data=f"leadstatus:{lead_id}:won"),
        InlineKeyboardButton("❌", callback_data=f"leadstatus:{lead_id}:lost")
    )
    kb.add(InlineKeyboardButton("📝 Note", callback_data=f"leadnote:{lead_id}"))
    return kb

def lang_kb():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🇬🇧 English", callback_data="lang:en"),
        InlineKeyboardButton("🇮🇳 हिंदी", callback_data="lang:hi")
    )
    return kb

# ==================== STARTUP ====================
async def on_startup(dp):
    try:
        logger.info("Deleting webhook...")
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("Bot started!")
        await notify_admin("🤖 Bot Started!")
        asyncio.create_task(daily_backup_task())
        asyncio.create_task(weekly_cleanup_task())
    except Exception as e:
        logger.error(f"on_startup error: {e}")

async def daily_backup_task():
    while True:
        try:
            await asyncio.sleep(86400)
            backup_path = backup_database()
            if backup_path:
                await notify_admin("💾 Backup done!")
        except Exception as e:
            logger.error(f"daily_backup_task error: {e}")

async def weekly_cleanup_task():
    while True:
        try:
            await asyncio.sleep(604800)
            deleted = cleanup_old_leads()
            await notify_admin(f"🧹 Cleaned {deleted} leads!")
        except Exception as e:
            logger.error(f"weekly_cleanup_task error: {e}")

# ==================== HANDLERS ====================
@dp.message_handler(commands=['start'])
async def cmd_start(msg: types.Message):
    try:
        if is_user_blocked(msg.from_user.id):
            return
        referrer_id = None
        payload = msg.get_args()
        if payload and payload.startswith("ref_"):
            try:
                referrer_id = int(payload.split("_")[1])
            except:
                referrer_id = None
        register_user(msg.from_user, referrer_id)
        incr_stat("starts", 1)
        if payload and payload.startswith("bot_"):
            bot_id = payload[4:]
            await open_product(msg.chat.id, msg.from_user, bot_id)
            return
        await msg.answer(t(msg.from_user.id, "welcome"), reply_markup=main_menu_kb(msg.from_user.id))
    except Exception as e:
        logger.error(f"cmd_start error: {e}")
        await msg.answer("Error. Try /start again.")

async def open_product(chat_id, user, bot_id, message_id=None):
    try:
        bot_data = get_bot_by_id(bot_id)
        if not bot_data:
            text = t(user.id, "product_not_found")
            if message_id:
                try:
                    await bot.edit_message_text(text, chat_id, message_id)
                except MessageNotModified:
                    pass
                except Exception:
                    await bot.send_message(chat_id, text)
            else:
                await bot.send_message(chat_id, text)
            return
        
        incr_bot_view(bot_id)
        add_recent_view(user.id, bot_id)
        log_analytics("bot_viewed", user.id, bot_id, bot_data.get("_category"))
        track_interest(user.id, bot_data.get("_category"), weight=1)
        
        title = escape_markdown(bot_data.get('title', ''))
        desc = escape_markdown(bot_data.get('description', ''))
        category_name = bot_data.get('_category_name', '')
        rating = get_bot_rating(bot_id)
        review_count = get_review_count(bot_id)
        
        if review_count > 0:
            stars = "⭐" * int(rating)
            rating_text = f"{stars} {rating}/5 ({review_count} reviews)"
        else:
            rating_text = "⭐ No reviews yet"
        
        status = bot_data.get('status', 'available')
        status_emoji = {"available": "✅", "sold": "🔴", "coming_soon": "🔜"}
        status_text = {"available": "Available", "sold": "Sold", "coming_soon": "Coming Soon"}
        
        caption = f"**{title}**\n\n"
        caption += f"{status_emoji.get(status, '✅')} Status: {status_text.get(status, 'Available')}\n"
        caption += f"📂 Category: {escape_markdown(category_name)}\n"
        caption += f"{rating_text}\n"
        caption += f"\n{desc}"
        
        if bot_data.get("demo"):
            caption += f"\n\n▶️ Demo: {escape_markdown(bot_data.get('demo'))}"
        # PRICE REMOVED - will discuss directly with customers
        if bot_data.get("tags"):
            tags_text = ', '.join([escape_markdown(tag) for tag in bot_data.get('tags', [])])
            caption += f"\n\n🏷 Tags: {tags_text}"
        
        if len(caption) > MAX_MESSAGE_LENGTH:
            caption = caption[:MAX_MESSAGE_LENGTH-50] + "..."
        
        kb = product_detail_kb(bot_data, uid=user.id)
        
        try:
            if message_id:
                if bot_data.get("photo_file_id"):
                    try:
                        await bot.edit_message_media(
                            types.InputMediaPhoto(bot_data["photo_file_id"], caption=caption, parse_mode="Markdown"),
                            chat_id,
                            message_id,
                            reply_markup=kb
                        )
                    except:
                        await bot.edit_message_caption(caption, chat_id, message_id, reply_markup=kb, parse_mode="Markdown")
                else:
                    await bot.edit_message_text(caption, chat_id, message_id, reply_markup=kb, parse_mode="Markdown")
            else:
                if bot_data.get("photo_file_id"):
                    await bot.send_photo(chat_id, bot_data["photo_file_id"], caption=caption, reply_markup=kb, parse_mode="Markdown")
                else:
                    await bot.send_message(chat_id, caption, reply_markup=kb, parse_mode="Markdown")
        except MessageNotModified:
            pass
        except Exception as e:
            logger.error(f"open_product markdown error: {e}")
            if bot_data.get("photo_file_id"):
                await bot.send_photo(chat_id, bot_data["photo_file_id"], caption=caption, reply_markup=kb)
            else:
                await bot.send_message(chat_id, caption, reply_markup=kb)
    except Exception as e:
        logger.error(f"open_product error: {e}")

@dp.message_handler(commands=['admin'])
async def cmd_admin(msg: types.Message):
    try:
        if not is_admin(msg.from_user.id):
            await msg.reply(t(msg.from_user.id, "not_admin"))
            return
        await msg.reply(t(msg.from_user.id, "admin_panel"), reply_markup=admin_panel_kb())
    except Exception as e:
        logger.error(f"cmd_admin error: {e}")

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("menu:"))
async def cb_menu(cq: types.CallbackQuery):
    try:
        uid = cq.from_user.id
        cmd = cq.data.split(":", 1)[1]
        
        if cmd == "browse":
            try:
                await bot.edit_message_text(
                    t(uid, "choose_category"),
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=categories_kb(uid)
                )
            except MessageNotModified:
                pass
        elif cmd == "search":
            await bot.send_message(uid, t(uid, "ask_search"))
            pending_search[uid] = True
        elif cmd == "trending":
            top = top_bots(10)
            if not top:
                await cq.answer("No trending bots!")
                return
            kb = InlineKeyboardMarkup(row_width=1)
            for bot_id, views in top:
                bot_data = get_bot_by_id(bot_id)
                if bot_data:
                    title = bot_data.get('title', bot_id)
                    rating = get_bot_rating(bot_id)
                    if rating > 0:
                        title = f"⭐{rating} {title} ({views} views)"
                    else:
                        title = f"{title} ({views} views)"
                    kb.add(InlineKeyboardButton(title, callback_data=f"bot:{bot_id}"))
            kb.add(InlineKeyboardButton(t(uid, "btn_back"), callback_data="menu:back"))
            try:
                await bot.edit_message_text(
                    t(uid, "trending_title"),
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=kb
                )
            except MessageNotModified:
                pass
        elif cmd == "referral":
            ref_link = get_referral_link(uid)
            ref_count = get_referral_count(uid)
            text = t(uid, "referral_text", count=ref_count, limit=REFERRAL_REWARD_LIMIT, link=ref_link)
            await bot.send_message(uid, text)
        elif cmd == "help":
            try:
                await bot.edit_message_text(
                    t(uid, "menu_help"),
                    cq.message.chat.id,
                    cq.message.message_id
                )
            except MessageNotModified:
                pass
        elif cmd == "back":
            try:
                await bot.edit_message_text(
                    t(uid, "menu_main"),
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=main_menu_kb(uid)
                )
            except MessageNotModified:
                pass
        elif cmd == "lang":
            try:
                await bot.edit_message_text(
                    "Select language:",
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=lang_kb()
                )
            except MessageNotModified:
                pass
        
        await cq.answer()
    except Exception as e:
        logger.error(f"cb_menu error: {e}")
        await cq.answer("Error occurred.")

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("lang:"))
async def cb_lang(cq: types.CallbackQuery):
    try:
        lang = cq.data.split(":", 1)[1]
        set_lang(cq.from_user.id, lang)
        await cq.answer(t(cq.from_user.id, "lang_switched"))
        try:
            await bot.edit_message_text(
                t(cq.from_user.id, "menu_main"),
                cq.message.chat.id,
                cq.message.message_id,
                reply_markup=main_menu_kb(cq.from_user.id)
            )
        except MessageNotModified:
            pass
    except Exception as e:
        logger.error(f"cb_lang error: {e}")
        await cq.answer("Error occurred.")

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("cat:"))
async def cb_cat(cq: types.CallbackQuery):
    try:
        slug = cq.data.split(":", 1)[1]
        # Get actual category name from data
        data = load_products()
        cat_name = slug
        for cat in data.get("categories", []):
            if cat["slug"] == slug:
                cat_name = cat["name"]
                break
                
        if cq.message.photo:
            await bot.send_message(
                cq.message.chat.id,
                f"📂 {escape_markdown(cat_name)}",
                reply_markup=bots_list_kb(slug, page=0, uid=cq.from_user.id)
            )
            try:
                await cq.message.delete()
            except:
                pass
        else:
            try:
                await bot.edit_message_text(
                    f"📂 {escape_markdown(cat_name)}",
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=bots_list_kb(slug, page=0, uid=cq.from_user.id)
                )
            except MessageNotModified:
                pass
        await cq.answer()
    except Exception as e:
        logger.error(f"cb_cat error: {e}")
        await cq.answer("Error occurred.")

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("catnav:"))
async def cb_catnav(cq: types.CallbackQuery):
    try:
        parts = cq.data.split(":", 3)
        slug, page = parts[1], int(parts[2])
        
        # Get actual category name
        data = load_products()
        cat_name = slug
        for cat in data.get("categories", []):
            if cat["slug"] == slug:
                cat_name = cat["name"]
                break
        
        if cq.message.photo:
            await bot.send_message(
                cq.message.chat.id,
                f"📂 {escape_markdown(cat_name)}",
                reply_markup=bots_list_kb(slug, page=page, uid=cq.from_user.id)
            )
            try:
                await cq.message.delete()
            except:
                pass
        else:
            try:
                await bot.edit_message_text(
                    f"📂 {escape_markdown(cat_name)}",
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=bots_list_kb(slug, page=page, uid=cq.from_user.id)
                )
            except MessageNotModified:
                pass
        await cq.answer()
    except Exception as e:
        logger.error(f"cb_catnav error: {e}")
        await cq.answer("Error occurred.")

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("bot:"))
async def cb_bot(cq: types.CallbackQuery):
    try:
        bot_id = cq.data.split(":", 1)[1]
        await open_product(cq.from_user.id, cq.from_user, bot_id, cq.message.message_id)
        await cq.answer()
    except Exception as e:
        logger.error(f"cb_bot error: {e}")
        await cq.answer("Error occurred.")

# Save/Unsave handlers
@dp.callback_query_handler(lambda c: c.data and c.data.startswith("save:"))
async def cb_save(cq: types.CallbackQuery):
    try:
        pid = cq.data.split(":", 1)[1]
        data = load_users()
        u = data["users"].setdefault(str(cq.from_user.id), {})
        sl = u.setdefault("saved", [])
        if pid not in sl:
            sl.append(pid)
            save_users(data)
            await cq.answer(t(cq.from_user.id, "saved_item"))
        else:
            await cq.answer("Already saved!")
    except Exception as e:
        logger.error(f"cb_save error: {e}")
        await cq.answer("Error occurred.")

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("unsave:"))
async def cb_unsave(cq: types.CallbackQuery):
    try:
        pid = cq.data.split(":", 1)[1]
        data = load_users()
        u = data["users"].setdefault(str(cq.from_user.id), {})
        sl = u.setdefault("saved", [])
        if pid in sl:
            sl.remove(pid)
            save_users(data)
            await cq.answer(t(cq.from_user.id, "unsaved_item"))
    except Exception as e:
        logger.error(f"cb_unsave error: {e}")
        await cq.answer("Error occurred.")

# Wishlist handlers
@dp.callback_query_handler(lambda c: c.data and c.data.startswith("wish:"))
async def cb_wish(cq: types.CallbackQuery):
    try:
        pid = cq.data.split(":", 1)[1]
        data = load_users()
        u = data["users"].setdefault(str(cq.from_user.id), {})
        wl = u.setdefault("wishlist", [])
        if pid not in wl:
            wl.append(pid)
            save_users(data)
            await cq.answer(t(cq.from_user.id, "wishlist_added"))
        else:
            await cq.answer("Already in wishlist!")
    except Exception as e:
        logger.error(f"cb_wish error: {e}")
        await cq.answer("Error occurred.")

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("unwish:"))
async def cb_unwish(cq: types.CallbackQuery):
    try:
        pid = cq.data.split(":", 1)[1]
        data = load_users()
        u = data["users"].setdefault(str(cq.from_user.id), {})
        wl = u.setdefault("wishlist", [])
        if pid in wl:
            wl.remove(pid)
            save_users(data)
            await cq.answer(t(cq.from_user.id, "wishlist_removed"))
    except Exception as e:
        logger.error(f"cb_unwish error: {e}")
        await cq.answer("Error occurred.")

# Saved/Wishlist list handlers
@dp.callback_query_handler(lambda c: c.data == "saved:list")
async def cb_saved_list(cq: types.CallbackQuery):
    try:
        data = load_users()
        sl = data["users"].get(str(cq.from_user.id), {}).get("saved", [])
        if not sl:
            await cq.answer(t(cq.from_user.id, "no_saved"))
            return
        kb = InlineKeyboardMarkup(row_width=1)
        for pid in sl[:30]:
            bot_data = get_bot_by_id(pid)
            if bot_data:
                title = bot_data.get('title', pid)
                cat_name = bot_data.get('_category_name', '')
                btn_text = f"💾 {title}"
                if cat_name:
                    btn_text += f" ({cat_name})"
                kb.add(InlineKeyboardButton(btn_text, callback_data=f"bot:{pid}"))
        kb.add(InlineKeyboardButton(t(cq.from_user.id, "btn_back"), callback_data="menu:back"))
        try:
            await bot.edit_message_text(
                "💾 Saved:",
                cq.message.chat.id,
                cq.message.message_id,
                reply_markup=kb
            )
        except MessageNotModified:
            pass
        await cq.answer()
    except Exception as e:
        logger.error(f"cb_saved_list error: {e}")
        await cq.answer("Error occurred.")

@dp.callback_query_handler(lambda c: c.data == "wishlist:list")
async def cb_wishlist_list(cq: types.CallbackQuery):
    try:
        data = load_users()
        wl = data["users"].get(str(cq.from_user.id), {}).get("wishlist", [])
        if not wl:
            await cq.answer(t(cq.from_user.id, "no_wishlist"))
            return
        kb = InlineKeyboardMarkup(row_width=1)
        for pid in wl[:30]:
            bot_data = get_bot_by_id(pid)
            if bot_data:
                title = bot_data.get('title', pid)
                cat_name = bot_data.get('_category_name', '')
                btn_text = f"💝 {title}"
                if cat_name:
                    btn_text += f" ({cat_name})"
                kb.add(InlineKeyboardButton(btn_text, callback_data=f"bot:{pid}"))
        kb.add(InlineKeyboardButton(t(cq.from_user.id, "btn_back"), callback_data="menu:back"))
        try:
            await bot.edit_message_text(
                "💝 Wishlist:",
                cq.message.chat.id,
                cq.message.message_id,
                reply_markup=kb
            )
        except MessageNotModified:
            pass
        await cq.answer()
    except Exception as e:
        logger.error(f"cb_wishlist_list error: {e}")
        await cq.answer("Error occurred.")

# Share and review handlers
@dp.callback_query_handler(lambda c: c.data and c.data.startswith("share:"))
async def cb_share(cq: types.CallbackQuery):
    try:
        bot_id = cq.data.split(":", 1)[1]
        bot_data = get_bot_by_id(bot_id)
        if not bot_data:
            await cq.answer("Bot not found!")
            return
        share_link = f"https://t.me/{BOT_USERNAME}?start=bot_{bot_id}"
        share_text = f"📤 **Share:**\n\n"
        share_text += f"🤖 {escape_markdown(bot_data.get('title', ''))}\n"
        share_text += f"📂 {escape_markdown(bot_data.get('_category_name', ''))}\n\n"
        share_text += f"🔗 `{share_link}`\n\n"
        share_text += f"👆 Click to copy!"
        share_kb = InlineKeyboardMarkup()
        share_kb.add(InlineKeyboardButton("🔗 Open", url=share_link))
        try:
            await bot.send_message(cq.from_user.id, share_text, parse_mode="Markdown", reply_markup=share_kb)
        except:
            await bot.send_message(cq.from_user.id, share_text, reply_markup=share_kb)
        await cq.answer("✅ Share link sent!")
    except Exception as e:
        logger.error(f"cb_share error: {e}")
        await cq.answer("Error occurred.")

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("review:"))
async def cb_review(cq: types.CallbackQuery):
    try:
        bot_id = cq.data.split(":", 1)[1]
        pending_review[cq.from_user.id] = bot_id
        await bot.send_message(cq.from_user.id, t(cq.from_user.id, "review_prompt"))
        await cq.answer()
    except Exception as e:
        logger.error(f"cb_review error: {e}")
        await cq.answer("Error occurred.")

# Request handlers
@dp.callback_query_handler(lambda c: c.data and c.data.startswith("request:start:"))
async def cb_request_start(cq: types.CallbackQuery):
    try:
        if not can_request_today(cq.from_user.id):
            await cq.answer(t(cq.from_user.id, "request_limit"), show_alert=True)
            return
        bot_id = cq.data.split(":", 2)[2]
        request_states[cq.from_user.id] = {
            "bot_id": bot_id,
            "step": "requirements",
            "requirements": "",
            "budget_text": ""
        }
        bot_data = get_bot_by_id(bot_id)
        if bot_data:
            track_interest(cq.from_user.id, bot_data.get("_category"), weight=5)
        await bot.send_message(cq.from_user.id, t(cq.from_user.id, "request_step1"))
        await cq.answer()
    except Exception as e:
        logger.error(f"cb_request_start error: {e}")
        await cq.answer("Error occurred.")

# Gallery handler
@dp.callback_query_handler(lambda c: c.data and c.data.startswith("gallery:"))
async def cb_gallery(cq: types.CallbackQuery):
    try:
        pid = cq.data.split(":", 1)[1]
        bot_data = get_bot_by_id(pid)
        if not bot_data or not bot_data.get("gallery"):
            await cq.answer(t(cq.from_user.id, "no_images"), show_alert=True)
            return
        await bot.send_message(cq.from_user.id, t(cq.from_user.id, "gallery_title", title=escape_markdown(bot_data['title'])))
        for fid in bot_data.get("gallery", [])[:MAX_GALLERY_IMAGES]:
            try:
                await bot.send_photo(cq.from_user.id, fid)
                await asyncio.sleep(0.5)
            except Exception as e:
                logger.error(f"Gallery photo error: {e}")
                continue
        await cq.answer()
    except Exception as e:
        logger.error(f"cb_gallery error: {e}")
        await cq.answer("Error occurred.")

# ==================== ADMIN HANDLERS - COMPLETE & FIXED ====================

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("admin:"))
async def cb_admin(cq: types.CallbackQuery):
    try:
        uid = cq.from_user.id
        if not is_admin(uid):
            await cq.answer(t(uid, "not_admin"), show_alert=True)
            return
        
        parts = cq.data.split(":", 4)
        cmd = parts[1]
        
        if cmd == "panel":
            try:
                await bot.edit_message_text(
                    "👑 Admin Panel",
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=admin_panel_kb()
                )
            except MessageNotModified:
                pass
                
        elif cmd == "managebots":
            page = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
            try:
                await bot.edit_message_text(
                    "✏️ Manage Bots:",
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=admin_manage_bots_kb(page=page)
                )
            except MessageNotModified:
                pass
                
        elif cmd == "categories":
            try:
                await bot.edit_message_text(
                    "📂 Categories:",
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=admin_categories_kb()
                )
            except MessageNotModified:
                pass
                
        elif cmd == "users":
            page = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
            try:
                await bot.edit_message_text(
                    "👥 Users:",
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=admin_users_kb(page=page)
                )
            except MessageNotModified:
                pass
                
        elif cmd == "leads":
            page = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
            try:
                await bot.edit_message_text(
                    "📋 Leads:",
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=admin_leads_kb(page=page)
                )
            except MessageNotModified:
                pass
                
        elif cmd == "addbot":
            try:
                await bot.edit_message_text(
                    "➕ Add Bot\n\nSelect category:",
                    cq.message.chat.id,
                    cq.message.message_id,
                    reply_markup=admin_select_category_kb()
                )
            except MessageNotModified:
                pass
                
        elif cmd == "addtocat":
            category_slug = parts[2]
            pending_admin_input[uid] = {
                "action": "add_product",
                "category": category_slug,
                "step": "title"
            }
            await bot.send_message(uid, "📝 Send bot title:")
            await cq.answer("✅ Category selected!")
            
        elif cmd == "addcat":
            pending_admin_input[uid] = {"action": "add_category"}
            await bot.send_message(uid, "📝 Send new category name:")
            await cq.answer("✅ Send category name")
            
        elif cmd == "editbot":
            bot_id = parts[2]
            bot_data = get_bot_by_id(bot_id)
            if bot_data:
                edit_text = f"✏️ Edit: {bot_data.get('title', bot_id)}\n\n"
                edit_text += f"📂 Category: {bot_data.get('_category_name', 'Unknown')}\n"
                edit_text += f"📊 Status: {bot_data.get('status', 'available')}\n"
                try:
                    await bot.edit_message_text(
                        edit_text,
                        cq.message.chat.id,
                        cq.message.message_id,
                        reply_markup=admin_edit_bot_kb(bot_id)
                    )
                except MessageNotModified:
                    pass
            else:
                await cq.answer("Bot not found!")
                
        elif cmd == "editfield":
            bot_id, field = parts[2], parts[3]
            pending_admin_input[uid] = {
                "action": "edit_field",
                "bot_id": bot_id,
                "field": field
            }
            field_names = {
                "title": "Title",
                "description": "Description", 
                "demo": "Demo URL",
                "tags": "Tags (comma separated)",
                "status": "Status (available/sold/coming_soon)"
            }
            await bot.send_message(uid, f"📝 Send new {field_names.get(field, field)}:")
            await cq.answer(f"✅ Editing {field}")
            
        elif cmd == "deletebot":
            bot_id = parts[2]
            if delete_product(bot_id):
                await cq.answer("✅ Bot deleted!")
                try:
                    await bot.edit_message_text(
                        "✏️ Manage Bots:",
                        cq.message.chat.id,
                        cq.message.message_id,
                        reply_markup=admin_manage_bots_kb()
                    )
                except MessageNotModified:
                    pass
            else:
                await cq.answer("❌ Failed to delete!")
                
        elif cmd == "leaddetail":
            lead_id = parts[2]
            try:
                conn = sqlite3.connect(DB_FILE)
                cur = conn.cursor()
                cur.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
                lead = cur.fetchone()
                conn.close()
                
                if lead:
                    lid, user_id, username, first_name, bot_id, requirements, budget_text, status, notes, created_at, updated_at = lead
                    
                    detail_text = f"📋 Lead #{lid}\n\n"
                    detail_text += f"👤 User: {username or first_name} ({user_id})\n"
                    detail_text += f"🤖 Bot: {bot_id}\n"
                    detail_text += f"📊 Status: {status}\n"
                    detail_text += f"📅 Created: {created_at[:10]}\n\n"
                    detail_text += f"📝 Requirements:\n{requirements}\n\n"
                    detail_text += f"💰 Budget: {budget_text}\n"
                    
                    if notes:
                        detail_text += f"\n📋 Notes:\n{notes}"
                    
                    try:
                        await bot.edit_message_text(
                            detail_text,
                            cq.message.chat.id,
                            cq.message.message_id,
                            reply_markup=lead_action_kb(lead_id)
                        )
                    except MessageNotModified:
                        pass
                else:
                    await cq.answer("Lead not found!")
            except Exception as e:
                logger.error(f"leaddetail error: {e}")
                await cq.answer("Error loading lead!")
                
        elif cmd == "userdetail":
            user_id = parts[2]
            users_data = load_users()
            user_info = users_data.get("users", {}).get(user_id, {})
            if user_info:
                info_text = f"👤 User Details\n\n"
                info_text += f"🆔 ID: {user_id}\n"
                info_text += f"👤 Name: {user_info.get('first_name', 'N/A')}\n"
                info_text += f"📞 Username: @{user_info.get('username', 'N/A')}\n"
                info_text += f"🌐 Language: {user_info.get('lang', 'en')}\n"
                info_text += f"📅 Joined: {user_info.get('joined_at', 'N/A')[:10]}\n"
                info_text += f"🎁 Referrals: {user_info.get('referral_count', 0)}\n"
                info_text += f"💾 Saved: {len(user_info.get('saved', []))}\n"
                info_text += f"💝 Wishlist: {len(user_info.get('wishlist', []))}\n"
                blocked_status = "🚫 Blocked" if user_info.get('is_blocked') else "✅ Active"
                info_text += f"📊 Status: {blocked_status}"
                try:
                    await bot.edit_message_text(
                        info_text,
                        cq.message.chat.id,
                        cq.message.message_id,
                        reply_markup=admin_user_actions_kb(user_id)
                    )
                except MessageNotModified:
                    pass
            else:
                await cq.answer("User not found!")
                
        elif cmd == "block":
            user_id = int(parts[2])
            block_user(user_id)
            await cq.answer("✅ User blocked!")
            
        elif cmd == "unblock":
            user_id = int(parts[2])
            unblock_user(user_id)
            await cq.answer("✅ User unblocked!")
            
        elif cmd == "backup":
            backup_path = backup_database()
            if backup_path:
                await cq.answer("✅ Backup created!")
                await notify_admin(f"💾 Manual backup: {backup_path}")
            else:
                await cq.answer("❌ Backup failed!")
                
        elif cmd == "cleanup":
            deleted = cleanup_old_leads()
            await cq.answer(f"🧹 Cleaned {deleted} leads!")
            
        elif cmd == "stats":
            starts, searches, requests = get_stat("starts"), get_stat("searches"), get_stat("requests")
            users_count = len(load_users().get("users", {}))
            conv = get_conversion_rate()
            tb = top_bots(5)
            data = load_products()
            prod_map = {}
            for cat in data.get("categories", []):
                for b in cat.get("bots", []):
                    prod_map[b['id']] = b.get('title')
            
            text = f"📊 Stats\n\n"
            text += f"▪️ Starts: {starts}\n"
            text += f"▪️ Users: {users_count}\n"
            text += f"▪️ Searches: {searches}\n"
            text += f"▪️ Requests: {requests}\n"
            text += f"▪️ Conv: {conv:.1f}%\n\n"
            text += f"🔥 Top 5:\n"
            for i, (botid, views) in enumerate(tb, 1):
                rating = get_bot_rating(botid)
                rating_str = f"⭐{rating} " if rating > 0 else ""
                text += f"{i}. {rating_str}{escape_markdown(prod_map.get(botid, botid))}: {views}\n"
            
            try:
                await bot.edit_message_text(text, cq.message.chat.id, cq.message.message_id)
            except:
                await bot.send_message(uid, text)
                
        elif cmd == "broadcast":
            await bot.send_message(uid, "📣 Send broadcast message:")
            pending_admin_input[uid] = {"action": "broadcast"}
            await cq.answer("✅ Send broadcast message")
            
        elif cmd == "export":
            try:
                import json
                export_data = {
                    "products": load_products(),
                    "users_count": len(load_users().get("users", {})),
                    "stats": load_stats(),
                    "leads_count": len(get_leads()),
                    "export_date": datetime.now().isoformat()
                }
                with open(f"export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", "w") as f:
                    json.dump(export_data, f, indent=2)
                await cq.answer("✅ Data exported!")
            except Exception as e:
                await cq.answer(f"❌ Export failed: {str(e)}")
        
        await cq.answer()
    except Exception as e:
        logger.error(f"cb_admin error: {e}")
        await cq.answer("❌ Error occurred!")

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("leadstatus:"))
async def cb_leadstatus(cq: types.CallbackQuery):
    try:
        parts = cq.data.split(":", 2)
        if len(parts) != 3:
            await cq.answer("Invalid data")
            return
        lid_str = parts[1]
        status = parts[2]
        if not lid_str or lid_str == "None":
            await cq.answer("Invalid lead ID")
            return
        lid = int(lid_str)
        update_lead_status(lid, status)
        await cq.answer(f"✅ Lead #{lid} → {status}")
    except ValueError:
        await cq.answer("Invalid lead ID")
    except Exception as e:
        logger.error(f"cb_leadstatus error: {e}")
        await cq.answer("Error occurred")

# ==================== MISSING NOTES HANDLER - FIXED ====================

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("leadnote:"))
async def cb_leadnote(cq: types.CallbackQuery):
    try:
        if not is_admin(cq.from_user.id):
            await cq.answer("Not authorized")
            return
            
        lead_id = cq.data.split(":", 1)[1]
        pending_admin_input[cq.from_user.id] = {
            "action": "add_lead_note",
            "lead_id": lead_id
        }
        await bot.send_message(cq.from_user.id, f"📝 Send note for Lead #{lead_id}:")
        await cq.answer("✅ Send note")
    except Exception as e:
        logger.error(f"cb_leadnote error: {e}")
        await cq.answer("Error occurred")

# ==================== REQUEST FLOW HANDLER ====================

async def handle_request_flow(msg: types.Message):
    try:
        uid = msg.from_user.id
        state = request_states.get(uid)
        if not state:
            return False
        
        text = msg.text.strip()
        step = state["step"]
        
        if step == "requirements":
            state["requirements"] = text
            state["step"] = "budget"
            await msg.reply(t(uid, "request_step2"))
            return True
        elif step == "budget":
            state["budget_text"] = text
            add_request_date(uid)
            lead_id = save_lead(msg.from_user, state["bot_id"], state["requirements"], state["budget_text"])
            
            bot_data = get_bot_by_id(state["bot_id"])
            bot_title = bot_data.get('title', state["bot_id"]) if bot_data else state["bot_id"]
            
            lead_text = (f"🆕 NEW LEAD\n\n"
                f"📋 #{lead_id}\n"
                f"👤 {msg.from_user.id}\n"
                f"📛 {escape_markdown(msg.from_user.first_name or '')}\n"
                f"📞 @{msg.from_user.username or 'No username'}\n"
                f"🤖 {escape_markdown(bot_title)}\n\n"
                f"📝 Requirements:\n{escape_markdown(state['requirements'])}\n\n"
                f"💰 Budget: {escape_markdown(state['budget_text'])}")
            
            await notify_admin(lead_text, reply_markup=lead_action_kb(lead_id))
            request_states.pop(uid, None)
            await msg.reply(t(uid, "request_thanks"), reply_markup=ReplyKeyboardRemove())
            return True
        
        return False
    except Exception as e:
        logger.error(f"handle_request_flow error: {e}")
        return False

# ==================== SEARCH HANDLER ====================

async def handle_search(msg: types.Message):
    try:
        uid = msg.from_user.id
        if not pending_search.get(uid):
            return False
        
        pending_search.pop(uid, None)
        kw = msg.text.strip().lower()
        if not kw:
            return True
        
        toks = [k for k in kw.split() if k]
        data = load_products()
        results = []
        
        for cat in data.get("categories", []):
            for b in cat.get("bots", []):
                search_fields = [
                    b.get('title', '').lower(),
                    b.get('description', '').lower(),
                    ' '.join(b.get('tags', [])).lower(),
                    cat.get('name', '').lower()
                ]
                hay = ' '.join(search_fields)
                if all(tok in hay for tok in toks):
                    b["_category_name"] = cat.get("name", "")
                    b["_category_slug"] = cat.get("slug", "")
                    results.append(b)
        
        if not results:
            await msg.reply(t(uid, "no_results", kw=escape_markdown(kw)))
            return True
        
        incr_stat("searches", 1)
        kb = InlineKeyboardMarkup(row_width=1)
        
        for b in results[:15]:
            title = b.get('title', '')
            cat_name = b.get('_category_name', '')
            rating = get_bot_rating(b['id'])
            if rating > 0:
                title = f"⭐{rating} {title}"
            btn_text = f"{title} ({cat_name})"
            kb.add(InlineKeyboardButton(btn_text, callback_data=f"bot:{b.get('id')}"))
        
        kb.add(InlineKeyboardButton(t(uid, "btn_back"), callback_data="menu:back"))
        await msg.reply(f"🔍 Found {len(results)} for: {escape_markdown(kw)}", reply_markup=kb)
        return True
    except Exception as e:
        logger.error(f"handle_search error: {e}")
        return False

# ==================== ADMIN INPUT HANDLER ====================

async def handle_admin_input(msg: types.Message):
    try:
        uid = msg.from_user.id
        if not is_admin(uid) or uid not in pending_admin_input:
            return False
        
        input_data = pending_admin_input[uid]
        action = input_data["action"]
        
        if action == "add_category":
            cat_name = msg.text.strip()
            if not cat_name:
                await msg.reply("❌ Category name cannot be empty!")
                pending_admin_input.pop(uid, None)
                return True
            
            # Add new category
            data = load_products()
            import uuid
            slug = re.sub(r'[^a-z0-9]+', '_', cat_name.lower()).strip('_') or 'category'
            
            # Ensure unique slug
            existing_slugs = [c['slug'] for c in data.get('categories', [])]
            original_slug = slug
            counter = 1
            while slug in existing_slugs:
                slug = f"{original_slug}_{counter}"
                counter += 1
            
            # Add category
            data.setdefault('categories', []).append({
                "slug": slug,
                "name": cat_name,
                "bots": []
            })
            save_products(data)
            
            await msg.reply(f"✅ Category '{cat_name}' added successfully!")
            pending_admin_input.pop(uid, None)
            return True
            
        elif action == "add_lead_note":
            lead_id = input_data["lead_id"]
            note_text = msg.text.strip()
            if not note_text:
                await msg.reply("❌ Note cannot be empty!")
                pending_admin_input.pop(uid, None)
                return True
            
            # Update lead note in database
            try:
                conn = sqlite3.connect(DB_FILE)
                cur = conn.cursor()
                cur.execute("UPDATE leads SET notes = ?, updated_at = ? WHERE id = ?",
                           (note_text, datetime.utcnow().isoformat(), lead_id))
                conn.commit()
                conn.close()
                
                await msg.reply(f"✅ Note added to Lead #{lead_id}")
                pending_admin_input.pop(uid, None)
                return True
            except Exception as e:
                logger.error(f"add_lead_note error: {e}")
                await msg.reply("❌ Failed to add note!")
                pending_admin_input.pop(uid, None)
                return True
        
        elif action == "add_product":
            step = input_data.get("step", "title")
            
            if step == "title":
                input_data["title"] = msg.text.strip()
                input_data["step"] = "description"
                await msg.reply("📄 Send bot description:")
                return True
            elif step == "description":
                input_data["description"] = msg.text.strip()
                # Skip price step, create product directly
                product_data = {
                    "title": input_data["title"],
                    "description": input_data["description"],
                    "status": "available",
                    "tags": [],
                    "demo": None,
                    "gallery": [],
                    "photo_file_id": None
                }
                
                product_id = add_product(input_data["category"], product_data)
                if product_id:
                    await msg.reply(f"✅ Product added successfully!\n\nID: {product_id}\nTitle: {product_data['title']}")
                else:
                    await msg.reply("❌ Failed to add product!")
                
                pending_admin_input.pop(uid, None)
                return True
        
        elif action == "edit_field":
            bot_id = input_data["bot_id"]
            field = input_data["field"]
            value = msg.text.strip()
            
            # Handle photo uploads
            if field == "photo" and msg.photo:
                value = msg.photo[-1].file_id
            
            if update_product(bot_id, field, value):
                await msg.reply(f"✅ Updated {field} successfully!")
            else:
                await msg.reply(f"❌ Failed to update {field}!")
            
            pending_admin_input.pop(uid, None)
            return True
        
        elif action == "broadcast":
            # Handle broadcast message
            broadcast_text = msg.text or msg.caption
            if broadcast_text:
                users_data = load_users().get("users", {})
                sent_count = 0
                
                await msg.reply("📣 Broadcasting... Please wait.")
                
                for user_id in users_data.keys():
                    try:
                        if msg.photo:
                            await bot.send_photo(int(user_id), msg.photo[-1].file_id, caption=broadcast_text)
                        else:
                            await bot.send_message(int(user_id), broadcast_text)
                        sent_count += 1
                        await asyncio.sleep(0.05)  # Rate limiting
                    except Exception as e:
                        logger.error(f"Broadcast error for {user_id}: {e}")
                        continue
                
                await msg.reply(f"📣 Broadcast completed!\n\nSent to {sent_count} users.")
            else:
                await msg.reply("❌ No message content found!")
            
            pending_admin_input.pop(uid, None)
            return True
        
        return False
    except Exception as e:
        logger.error(f"handle_admin_input error: {e}")
        return False

# ==================== MAIN MESSAGE ROUTER ====================

@dp.message_handler(content_types=['text', 'photo'])
async def unified_router(msg: types.Message):
    try:
        if is_user_blocked(msg.from_user.id):
            return
        
        now = time.time()
        last = _last_msg_ts.get(msg.from_user.id, 0)
        if now - last < COOLDOWN_SECONDS:
            return
        _last_msg_ts[msg.from_user.id] = now
        
        uid = msg.from_user.id
        text = msg.text.strip() if msg.text else ""
        
        # Handle review input
        if uid in pending_review:
            bot_id = pending_review.pop(uid)
            try:
                rating = int(text)
                if 1 <= rating <= 5:
                    add_review(bot_id, rating)
                    await msg.reply(t(uid, "review_thanks"))
                    return
            except:
                pass
        
        # Handle admin input
        if await handle_admin_input(msg):
            return
        
        # Handle request flow
        if await handle_request_flow(msg):
            return
        
        # Handle search
        if await handle_search(msg):
            return
        
        # Default response
        await msg.reply("Use /start to begin", reply_markup=main_menu_kb(uid))
    except Exception as e:
        logger.error(f"unified_router error: {e}")

# ==================== RUN ====================
if __name__ == "__main__":
    try:
        ensure_files()
        init_db()
        logger.info("🚀 Starting Complete Bot...")
        executor.start_polling(dp, skip_updates=True, on_startup=on_startup)
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        sys.exit(1)
