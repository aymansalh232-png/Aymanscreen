import os
import asyncio
from playwright.async_api import async_playwright
import telegram
from datetime import datetime

TG_TOKEN = os.environ["TG_TOKEN"]
TG_CHAT_ID = os.environ["TG_CHAT_ID"]
SYMBOL = "BITSTAMP:BTCUSD"

TIMEFRAMES = [
    {"interval": "D", "label": "Daily"},
    {"interval": "240", "label": "4H"},
    {"interval": "60", "label": "1H"},
    {"interval": "15", "label": "15m"},
    {"interval": "5", "label": "5m"},
]

async def capture_all(browser):
    results = []
    session_id = os.environ.get("TV_SESSION_ID")
    session_id_sign = os.environ.get("TV_SESSION_ID_SIGN")

    for tf in TIMEFRAMES:
        try:
            url = f"https://www.tradingview.com/chart/?symbol={SYMBOL}&interval={tf['interval']}"
            context = await browser.new_context(
                viewport={'width': 1280, 'height': 800},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            if session_id and session_id_sign:
                await context.add_cookies([
                    {"name": "sessionid", "value": session_id, "domain": ".tradingview.com", "path": "/"},
                    {"name": "sessionid_sign", "value": session_id_sign, "domain": ".tradingview.com", "path": "/"}
                ])
            page = await context.new_page()
            await page.goto(url, wait_until="domcontentloaded", timeout=60000)
            await page.wait_for_timeout(10000)
            try:
                await page.keyboard.press("Escape")
            except Exception:
                pass
            screenshot = await page.screenshot(type='png', full_page=False)
            results.append((screenshot, tf['label']))
            print(f"✅ OK: captured {tf['label']}")
            await context.close()
        except Exception as e:
            print(f"❌ FAIL: {tf['label']} -> {e}")
    return results

async def main():
    print("🚀 Starting capture...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=['--no-sandbox', '--disable-dev-shm-usage']
        )
        results = await capture_all(browser)
        await browser.close()

    if not results:
        print("⚠️ No images captured.")
        return

    print(f"📤 Sending {len(results)} images to Telegram...")
    
    bot = telegram.Bot(token=TG_TOKEN)
    media_group = []
    for img_bytes, label in results:
        media_group.append(
            telegram.InputMediaPhoto(
                media=img_bytes,
                caption=f"BTCUSD - {label} - {datetime.now().strftime('%H:%M')}"
            )
        )

    try:
        await bot.send_media_group(chat_id=TG_CHAT_ID, media=media_group)
        print("✅ Telegram send successful!")
    except Exception as e:
        print(f"❌ Telegram send failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
