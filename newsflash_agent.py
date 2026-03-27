#!/usr/bin/env python3
"""Newsflash agent: scrape URLs, summarize, and send Telegram one-liners."""

import os
import asyncio
import aiohttp
from bs4 import BeautifulSoup
import logging
from typing import List

# Optional OpenAI summarizer; fallback to heuristic if key not set
try:
    import openai
except ImportError:
    openai = None


# Ensure logs go both to console and a log file.
log_file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "newsflash_agent.log")
logger = logging.getLogger()
logger.setLevel(logging.INFO)

console_handler = logging.StreamHandler()
console_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
logger.addHandler(console_handler)

file_handler = logging.FileHandler(log_file_path)
file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
logger.addHandler(file_handler)

# Read from environment variables (set in shell or check_newsflash.sh)
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN") or ""
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID") or ""
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY") or ""

if openai and OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY

# Hardcode the sites you want to monitor here (replace these with your list):
HARDCODED_URLS = [
    "https://www.hindustantimes.com/feeds/rss/india-news/rssfeed.xml",
    "https://techcrunch.com/feed/",
    "https://hnrss.org/frontpage",
    "https://feeds.bbci.co.uk/news/rss.xml",
    "https://news.google.com/rss/search?q=when:24h+site:reuters.com&hl=en-US&gl=US&ceid=US:US",
    "https://openai.com/news/rss.xml",
    "https://huggingface.co/blog/feed.xml",
    "https://www.technologyreview.com/topic/artificial-intelligence/feed/",
    "https://theverge.com/rss/index.xml",
    "https://feeds.wired.com/wired/rss",
]

HEADERS = {
    "User-Agent": "newsflash-agent/1.0 (+https://github.com/user/newsflash)"
}


async def fetch_url(session: aiohttp.ClientSession, url: str) -> str:
    import ssl
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    async with session.get(url, headers=HEADERS, timeout=20, ssl=ssl_context) as r:
        r.raise_for_status()
        return await r.text()


def extract_readable_text(html: str, max_chars: int = 20_000) -> str:
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "aside"]):
        tag.extract()

    text = " ".join(t.strip() for t in soup.stripped_strings)
    return text[:max_chars]


async def openai_summarize(text: str) -> str:
    if not openai:
        raise RuntimeError("OpenAI SDK not available")
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is not set")

    prompt = (
        "You are a news summarization agent with a big-picture POV. "
        "Read the article text and produce one short sentence (one-liner) that captures the key news point, "
        "with simple, clear language, for a busy executive. "
        "Focus on what matters most.\n\n"
        f"Text:\n{text}\n\n"
        "One-line summary:"
    )

    response = await openai.ChatCompletion.acreate(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.5,
        max_tokens=60,
    )

    return response.choices[0].message.content.strip()


def heuristic_summarize(text: str, max_words: int = 20) -> str:
    words = text.split()
    if not words:
        return "No text found to summarize."

    headline = " ".join(words[:max_words])
    if len(words) <= max_words:
        return headline

    return headline + "..."


async def send_telegram_message(message: str):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        logging.error("TELEGRAM_TOKEN and TELEGRAM_CHAT_ID must be set")
        return

    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
    }

    import ssl
    ssl_context = ssl.create_default_context()
    ssl_context.check_hostname = False
    ssl_context.verify_mode = ssl.CERT_NONE
    
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=payload, timeout=20, ssl=ssl_context) as r:
            try:
                data = await r.json()
            except Exception as e:
                text = await r.text()
                logging.error("Telegram API error (status %d): %s", r.status, text[:200])
                return
            
            if not data.get("ok"):
                logging.error("Telegram failed: %s", data)
            else:
                logging.info("Sent to Telegram: %s", message[:80])


async def process_url(session: aiohttp.ClientSession, url: str) -> str:
    html = await fetch_url(session, url)
    text = extract_readable_text(html)

    if openai and OPENAI_API_KEY:
        try:
            return await openai_summarize(text)
        except Exception as e:
            logging.warning("OpenAI summarization failed (%s). Using heuristic summary.", e)

    return heuristic_summarize(text)


async def main(urls: List[str] = None, once: bool = False, interval_minutes: int = 20):
    urls = urls or HARDCODED_URLS

    while True:
        async with aiohttp.ClientSession() as session:
            for url in urls:
                logging.info("Scraping %s", url)
                try:
                    summary = await process_url(session, url)
                    short = summary if len(summary) < 300 else summary[:297] + "..."
                    message = f"<b>Newsflash</b> \n{url}\n{short}"
                    await send_telegram_message(message)
                except Exception as e:
                    logging.exception("Error processing %s: %s", url, e)

        if once:
            break

        logging.info("Sleeping %s minutes before next round.", interval_minutes)
        await asyncio.sleep(interval_minutes * 60)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Newsflash Telegram summary agent")
    parser.add_argument("--urls", nargs="*", help="Optional specific URLs to summarize")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    parser.add_argument("--interval", type=int, default=20, help="Minutes between checks")
    args = parser.parse_args()

    try:
        asyncio.run(main(urls=args.urls or None, once=args.once, interval_minutes=args.interval))
    except KeyboardInterrupt:
        logging.info("Stopped by user")
