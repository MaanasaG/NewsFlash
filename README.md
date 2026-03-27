# Newsflash Agent

Simple Python agent to scrape websites and send Telegram one-liner summaries.

## Requirements

- Python 3.10+
- `pip install aiohttp beautifulsoup4 openai` (openai optional)

## Environment variables

- `TELEGRAM_TOKEN` — your bot token from BotFather
- `TELEGRAM_CHAT_ID` — chat id or group id
- `OPENAI_API_KEY` — optional, if set it will generate better summaries

## Usage

1. Install:

```bash
pip install aiohttp beautifulsoup4 openai
```

2. Run:

```bash
export TELEGRAM_TOKEN="123:ABC"
export TELEGRAM_CHAT_ID="-987654321"
export OPENAI_API_KEY="sk-..."    # optional
python newsflash_agent.py --once
```

3. Periodic mode:

```bash
python newsflash_agent.py --interval 15
```

4. Custom URLs:

```bash
python newsflash_agent.py --urls https://example.com https://news.ycombinator.com --once
```

5. Hardcode your sources in the script:

Edit `HARDCODED_URLS` in `newsflash_agent.py` and set it to the websites you want to follow.

## Notes

- Big-picture POV is encoded in the OpenAI prompt.
- If OpenAI is missing, a fallback heuristic takes first words.
