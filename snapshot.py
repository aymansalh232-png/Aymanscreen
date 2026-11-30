import os
import asyncio
import requests
import json
from datetime import datetime

from playwright.async_api import async_playwright

import ai_analyzer
import trade_manager


TG_TOKEN = os.environ.get("TG_TOKEN")
TG_CHAT_ID = os.environ.get("TG_CHAT_ID")

SYMBOL = "BITSTAMP:BTCUSD"

# ==========================================
# SCALPING TIMEFRAMES
# ==========================================

TIMEFRAMES = [
    {"interval": "60", "label": "1H"},
    {"interval": "15", "label": "15m"},
    {"interval": "5", "label": "5m"},
    {"interval": "1", "label": "1m"},
]


# ==========================================
# TELEGRAM MESSAGE
# ==========================================

def send_telegram_message(message):

    if not TG_TOKEN or not TG_CHAT_ID:
        print("⚠️ Telegram credentials missing")
        return

    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage"

    payload = {
        "chat_id": TG_CHAT_ID,
        "text": message
    }

    try:
        r = requests.post(
            url,
            json=payload,
            timeout=30
        )

        print(
            f"Telegram message: {r.status_code}"
        )

    except Exception as e:

        print(
            f"❌ Telegram message error: {e}"
        )


# ==========================================
# CAPTURE TRADINGVIEW
# ==========================================

async def capture_all(browser):

    results = []

    session_id = os.environ.get(
        "TV_SESSION_ID"
    )

    session_id_sign = os.environ.get(
        "TV_SESSION_ID_SIGN"
    )

    for tf in TIMEFRAMES:

        try:

            print(
                f"\n📸 Capturing {tf['label']}..."
            )

            url = (
                f"https://www.tradingview.com/chart/"
                f"?symbol={SYMBOL}"
                f"&interval={tf['interval']}"
            )

            context = await browser.new_context(

                viewport={
                    "width": 1280,
                    "height": 800
                },

                user_agent=(
                    "Mozilla/5.0 "
                    "(Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 "
                    "(KHTML, like Gecko) "
                    "Chrome/120.0.0.0 "
                    "Safari/537.36"
                )
            )

            # اختياري - لا يحتاج تسجيل دخول
            if session_id and session_id_sign:

                await context.add_cookies([

                    {
                        "name": "sessionid",
                        "value": session_id,
                        "domain": ".tradingview.com",
                        "path": "/"
                    },

                    {
                        "name": "sessionid_sign",
                        "value": session_id_sign,
                        "domain": ".tradingview.com",
                        "path": "/"
                    }

                ])

            page = await context.new_page()

            await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            # انتظار تحميل الشارت
            await page.wait_for_timeout(
                10000
            )

            try:
                await page.keyboard.press(
                    "Escape"
                )
            except:
                pass

            screenshot = await page.screenshot(
                type="png",
                full_page=False
            )

            results.append(
                (
                    screenshot,
                    tf["label"]
                )
            )

            print(
                f"✅ OK: captured {tf['label']}"
            )

            await context.close()

        except Exception as e:

            print(
                f"❌ FAIL: "
                f"{tf['label']} -> {e}"
            )

    return results


# ==========================================
# SEND IMAGE TO TELEGRAM
# ==========================================

def send_photo_to_telegram(
    img_bytes,
    label
):

    if not TG_TOKEN or not TG_CHAT_ID:
        return

    url = (
        f"https://api.telegram.org/"
        f"bot{TG_TOKEN}/sendPhoto"
    )

    files = {
        "photo": (
            f"{label}.png",
            img_bytes,
            "image/png"
        )
    }

    payload = {
        "chat_id": TG_CHAT_ID,
        "caption": (
            f"BTCUSD - {label} - "
            f"{datetime.now().strftime('%H:%M')}"
        )
    }

    try:

        response = requests.post(
            url,
            data=payload,
            files=files,
            timeout=60
        )

        print(
            f"📤 Sent {label}: "
            f"{response.status_code}"
        )

    except Exception as e:

        print(
            f"❌ Telegram photo error: {e}"
        )


# ==========================================
# MAIN
# ==========================================

async def main():

    print()
    print("====================================")
    print("🚀 BTCUSD AUTO SCALPING SYSTEM")
    print("====================================")

    print(
        "📊 Timeframes: 1H / 15M / 5M / 1M"
    )

    print(
        "🤖 AI: Gemini"
    )

    print(
        "💹 Strategy: ICT + SMC + Price Action"
    )

    print(
        "===================================="
    )

    async with async_playwright() as p:

        browser = await p.chromium.launch(

            headless=True,

            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        )

        # ==================================
        # CAPTURE
        # ==================================

        results = await capture_all(
            browser
        )

        await browser.close()

    if not results:

        print(
            "⚠️ No images captured"
        )

        send_telegram_message(
            "⚠️ BTCUSD Scalping\n"
            "No charts captured."
        )

        return

    # ==================================
    # SEND PHOTOS TO TELEGRAM
    # ==================================

    print(
        "\n📤 Sending charts to Telegram..."
    )

    for img_bytes, label in results:

        send_photo_to_telegram(
            img_bytes,
            label
        )

    # ==================================
    # SAVE TEMPORARY IMAGES
    # ==================================

    os.makedirs(
        "charts",
        exist_ok=True
    )

    image_paths = []

    for img_bytes, label in results:

        filename = (
            f"charts/BTCUSD_{label}.png"
        )

        with open(
            filename,
            "wb"
        ) as f:

            f.write(img_bytes)

        image_paths.append(
            filename
        )

    # ==================================
    # GEMINI
    # ==================================

    print()
    print("====================================")
    print("🤖 Sending charts to Gemini...")
    print("====================================")

    try:

        signal = ai_analyzer.analyze_images(
            image_paths
        )

    except Exception as e:

        print(
            f"❌ Gemini error: {e}"
        )

        send_telegram_message(
            "⚠️ Gemini analysis failed."
        )

        return

    # ==================================
    # DISPLAY SIGNAL
    # ==================================

    telegram_message = (
        ai_analyzer.signal_to_telegram(
            signal
        )
    )

    print()
    print(
        "========== AI SIGNAL =========="
    )

    print(
        telegram_message
    )

    print(
        "==============================="
    )

    # ==================================
    # SEND AI RESULT
    # ==================================

    send_telegram_message(
        telegram_message
    )

    # ==================================
    # TRADE MANAGER
    # ==================================

    print()
    print(
        "===================================="
    )

    print(
        "🤖 Sending signal to MT5 manager..."
    )

    try:

        signal_json = json.dumps(
            signal,
            ensure_ascii=False
        )

        trade_manager.manage_trade(
            signal_json
        )

    except Exception as e:

        print(
            f"❌ Trade manager error: {e}"
        )

        send_telegram_message(
            "⚠️ Trade Manager error."

        )

        return

    print()
    print(
        "✅ Scalping cycle completed"
    )


if __name__ == "__main__":

    asyncio.run(
        main()
        )
