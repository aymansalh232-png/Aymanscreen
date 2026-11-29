import os
import asyncio
import requests
from datetime import datetime
from playwright.async_api import async_playwright

TG_TOKEN = os.environ.get("TG_TOKEN")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID")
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
            except:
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

    print("📤 Sending photos individually to Telegram...")
    
    # إرسال الصور واحدة تلو الأخرى لتجنب أي مشاكل في التنسيق
    for img_bytes, label in results:
        url = f"https://api.telegram.org/bot{TG_TOKEN}/sendPhoto"
        files = {'photo': (f'{label}.png', img_bytes, 'image/png')}
        payload = {
            'chat_id': TG_CHAT_ID,
            'caption': f"BTCUSD - {label} - {datetime.now().strftime('%H:%M')}"
        }
        try:
            resp = requests.post(url, data=payload, files=files, timeout=60)
            print(f"Sent {label}: Status {resp.status_code}")
        except Exception as e:
            print(f"Error sending {label}: {e}")

if __name__ == "__main__":
    asyncio.run(main())
