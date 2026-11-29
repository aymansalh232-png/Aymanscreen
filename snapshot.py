import os
import asyncio
import json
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
            
            # انتظار 10 ثواني لضمان تحميل الشارت بالكامل
            await page.wait_for_timeout(10000)
            
            try:
                await page.keyboard.press("Escape") # لإغلاق أي نوافذ منبثقة
            except:
                pass
                
            screenshot = await page.screenshot(type='png', full_page=False)
            results.append((screenshot, tf['label']))
            print(f"✅ تم التقاط: {tf['label']}")
            
            await context.close()
        except Exception as e:
            print(f"❌ فشل التقاط {tf['label']}: {e}")
            
    return results

async def main():
    print("🚀 بدء التقاط الصور...")
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=['--no-sandbox', '--disable-dev-shm-usage']
        )
        results = await capture_all(browser)
        await browser.close()

    if not results:
        print("⚠️ لم يتم التقاط أي صور.")
        return

    print(f"📤 جاري إرسال {len(results)} صور إلى تلغرام...")
    
    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMediaGroup"
    files = {}
    media = []
    
    for i, (img, label) in enumerate(results):
        key = f"photo{i}"
        files[key] = (f"{label}.png", img, "image/png")
        media.append({
            "type": "photo",
            "media": f"attach://{key}",
            "caption": f"BTCUSD - {label} - {datetime.now().strftime('%H:%M')}"
        })

    # إرسال البيانات بصيغة JSON (هذا هو الإصلاح)
    payload = {
        "chat_id": TG_CHAT_ID,
        "media": json.dumps(media)
    }

    try:
        resp = requests.post(
            url,
            data=payload,
            files=files,
            timeout=120
        )
        print("Telegram response:", resp.status_code, resp.text)
    except Exception as e:
        print(f"❌ خطأ أثناء الإرسال: {e}")

if __name__ == "__main__":
    asyncio.run(main())
