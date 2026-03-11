#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
📡 RSS КУРАТОР — ФОРМУЛА 80/15/5
Постит контент в Telegram канал 24/7.
Версия 2.0: с памятью (не повторяет посты)
"""

import os, sys, random, logging, feedparser, re
from datetime import datetime, timedelta
from telebot import TeleBot

# ========== НАСТРОЙКИ ==========
BOT_TOKEN = os.getenv("BOT_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID", "@prometheus_lab_1")
RSS_USEFUL = os.getenv("RSS_USEFUL", "https://habr.com/ru/rss/all/popular/24h/,https://vc.ru/rss").split(",")
RSS_FAILS = os.getenv("RSS_FAILS", "https://www.reddit.com/r/LocalLLaMA/new/.rss").split(",")
PRODUCT_MESSAGE = os.getenv("PRODUCT_MESSAGE", "💙 Кстати: простые шаблоны ИИ-агентов — в закреплённом сообщении канала.")
POSTED_FILE = os.getenv("POSTED_FILE", "/app/posted.txt")  # Файл для памяти
MAX_POSTED = 200  # Сколько последних постов помнить
# ===============================

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s", handlers=[
    logging.FileHandler("curator.log", encoding="utf-8"),
    logging.StreamHandler(sys.stdout)
])
logger = logging.getLogger(__name__)

bot = TeleBot(BOT_TOKEN)

# --- РАБОТА С ПАМЯТЬЮ (уже отправленные посты) ---

def load_posted():
    """Загружает список уже отправленных ссылок"""
    if os.path.exists(POSTED_FILE):
        try:
            with open(POSTED_FILE, "r", encoding="utf-8") as f:
                return set(line.strip() for line in f if line.strip())
        except:
            pass
    return set()

def save_posted(url, posted_set):
    """Сохраняет новую ссылку в память"""
    posted_set.add(url)
    # Оставляем только последние MAX_POSTED ссылок
    if len(posted_set) > MAX_POSTED:
        # Удаляем случайные старые (упрощённо)
        while len(posted_set) > MAX_POSTED:
            posted_set.pop()
    try:
        with open(POSTED_FILE, "w", encoding="utf-8") as f:
            for link in posted_set:
                f.write(link + "\n")
    except Exception as e:
        logger.error(f"Save posted error: {e}")

# --- ОСНОВНЫЕ ФУНКЦИИ ---

def get_random_entry(feeds, posted_set):
    """Выбирает случайную НЕ отправленную ранее запись"""
    # Пробуем до 20 раз найти непостнутую запись
    for _ in range(20):
        feed_url = random.choice(feeds)
        try:
            feed = feedparser.parse(feed_url)
            if feed.entries:
                entry = random.choice(feed.entries[:15])
                link = entry.get("link", "")
                if link and link not in posted_set:
                    return entry, link
        except Exception as e:
            logger.error(f"Parse error {feed_url}: {e}")
    return None, None

def clean_html(text):
    if not text: return ""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:250] + "..." if len(text) > 250 else text

def format_useful_post(entry):
    title = entry.get("title", "Без заголовка")
    link = entry.get("link", "")
    summary = clean_html(entry.get("summary", entry.get("description", "")))
    return f"🧠 <b>Полезное</b>\n\n📌 <b>{title}</b>\n🔗 <a href='{link}'>Источник</a>\n\n💬 {summary}\n\n#польза #ИИ #локально #ПрометейЛаб", link

def format_fail_post(entry):
    title = entry.get("title", "История")
    link = entry.get("link", "")
    return f"⚠️ <b>Урок</b>\n\n📌 <b>{title}</b>\n🔗 <a href='{link}'>Источник</a>\n\n💭 Из ошибок растём. Честно о проблемах.\n\n#провал #опыт #честно #ПрометейЛаб", link

def should_post_product():
    if random.randint(1, 100) > 5: return False
    last_file = "/app/last_product.txt"
    try:
        if os.path.exists(last_file):
            with open(last_file, "r", encoding="utf-8") as f:
                last = datetime.fromisoformat(f.read().strip())
                if datetime.now() - last < timedelta(days=3): return False
    except: pass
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
    
    # Загружаем память
    posted = load_posted()
    logger.info(f"📚 Loaded {len(posted)} posted URLs")
    
    roll = random.randint(1, 100)
    
    if roll <= 80:  # 80% польза
        logger.info("📊 Type: USEFUL (80%)")
        entry, link = get_random_entry(RSS_USEFUL, posted)
        if entry:
            text, post_link = format_useful_post(entry)
            if post_to_channel(text):
                save_posted(post_link, posted)
                logger.info(f"✅ Saved to memory: {post_link[:50]}...")
        else:
            logger.warning("⚠️ No NEW useful entry found (all posted or empty feeds)")
    
    elif roll <= 95:  # 15% провалы
        logger.info("📊 Type: FAIL (15%)")
        entry, link = get_random_entry(RSS_FAILS, posted)
        if entry:
            text, post_link = format_fail_post(entry)
            if post_to_channel(text):
                save_posted(post_link, posted)
        else:
            logger.warning("⚠️ No NEW fail entry found")
    
    else:  # 5% продукт
        logger.info("📊 Type: PRODUCT (5%)")
        if should_post_product():
            post_to_channel(PRODUCT_MESSAGE)
            logger.info("✅ Product post sent")
        else:
            logger.info("⏭️ Product post skipped")
    
    logger.info("✅ Curator finished")

if __name__ == "__main__":
    main()
