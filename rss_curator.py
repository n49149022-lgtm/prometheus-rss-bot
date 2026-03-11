#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
📡 RSS КУРАТОР — ФОРМУЛА 80/15/5
Постит контент в Telegram канал 24/7.
"""

import os, sys, random, logging, feedparser, re
from datetime import datetime, timedelta
from telebot import TeleBot

# ========== НАСТРОЙКИ ==========
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID", "@prometheus_lab_1")
RSS_USEFUL = os.getenv("RSS_USEFUL", "https://habr.com/ru/rss/flow/ai/,https://www.opennet.ru/opennews/opennews_all.rss").split(",")
RSS_FAILS = os.getenv("RSS_FAILS", "https://www.reddit.com/r/LocalLLaMA/new/.rss").split(",")
PRODUCT_MESSAGE = os.getenv("PRODUCT_MESSAGE", "💙 Кстати: простые шаблоны ИИ-агентов — в закреплённом сообщении канала.")
# ===============================

# Логгер
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("curator.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# ✅ ИСПРАВЛЕННАЯ СТРОКА (убран none_mode)
bot = TeleBot(BOT_TOKEN)

# --- ФУНКЦИИ ---

def get_random_entry(feeds):
    feed_url = random.choice(feeds)
    try:
        feed = feedparser.parse(feed_url)
        if feed.entries:
            return random.choice(feed.entries[:15])
    except Exception as e:
        logger.error(f"Parse error {feed_url}: {e}")
    return None

def clean_html(text):
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:250] + "..." if len(text) > 250 else text

def format_useful_post(entry):
    title = entry.get("title", "Без заголовка")
    link = entry.get("link", "")
    summary = clean_html(entry.get("summary", entry.get("description", "")))
    text = f"🧠 <b>Полезное</b>\n\n📌 <b>{title}</b>\n🔗 <a href='{link}'>Источник</a>\n\n💬 {summary}\n\n#польза #ИИ #локально #ПрометейЛаб"
    return text

def format_fail_post(entry):
    title = entry.get("title", "История")
    link = entry.get("link", "")
    text = f"⚠️ <b>Урок</b>\n\n📌 <b>{title}</b>\n🔗 <a href='{link}'>Источник</a>\n\n💭 Из ошибок растём. Честно о проблемах.\n\n#провал #опыт #честно #ПрометейЛаб"
    return text

def should_post_product():
    if random.randint(1, 100) > 5:
        return False
    last_file = "last_product.txt"
    try:
        if os.path.exists(last_file):
            with open(last_file, "r", encoding="utf-8") as f:
                last = datetime.fromisoformat(f.read().strip())
                if datetime.now() - last < timedelta(days=3):
                    return False
    except:
        pass
    with open(last_file, "w", encoding="utf-8") as f:
        f.write(datetime.now().isoformat())
    return True

def post_to_channel(text):
    try:
        bot.send_message(CHANNEL_ID, text, parse_mode="HTML", disable_web_page_preview=False)
        logger.info(f"✅ Posted: {text[:50]}...")
        return True
    except Exception as e:
        logger.error(f"❌ Send error: {e}")
        return False

def main():
    logger.info("🚀 Curator started")
    roll = random.randint(1, 100)
    
    if roll <= 80:
        logger.info("📊 Type: USEFUL (80%)")
        entry = get_random_entry(RSS_USEFUL)
        if entry:
            post_to_channel(format_useful_post(entry))
        else:
            logger.warning("⚠️ No useful entry found")
    
    elif roll <= 95:
        logger.info("📊 Type: FAIL (15%)")
        entry = get_random_entry(RSS_FAILS)
        if entry:
            post_to_channel(format_fail_post(entry))
        else:
            logger.warning("⚠️ No fail entry found")
    
    else:
        logger.info("📊 Type: PRODUCT (5%)")
        if should_post_product():
            post_to_channel(PRODUCT_MESSAGE)
            logger.info("✅ Product post sent")
        else:
            logger.info("⏭️ Product post skipped (too frequent)")
    
    logger.info("✅ Curator finished")

if __name__ == "__main__":
    main()
