import os
import asyncio
import time
import json
import requests

from datetime import datetime

from playwright.async_api import (
    async_playwright
)

import ai_analyzer
import trade_manager


TG_TOKEN = os.getenv(
    "TG_TOKEN"
)

TG_CHAT_ID = os.getenv(
    "TG_CHAT_ID"
)


# ==========================================
# EURUSD
# ==========================================

SYMBOL = "FX:EURUSD"


SCAN_INTERVAL = int(
    os.getenv(
        "SCAN_INTERVAL",
        "600"
    )
)


MAX_RUNS = int(
    os.getenv(
        "MAX_RUNS",
        "36"
    )
)


# ==========================================
# TIMEFRAMES
# ==========================================

TIMEFRAMES = [
    {
        "interval": "60",
        "label": "1H"
    },
    {
        "interval": "15",
        "label": "15M"
    },
    {
        "interval": "5",
        "label": "5M"
    },
    {
        "interval": "1",
        "label": "1M"
    }
]


# ==========================================
# TELEGRAM MESSAGE
# ==========================================

def send_telegram_message(
    message
):

    if not TG_TOKEN or not TG_CHAT_ID:

        print(
            "⚠️ Telegram secrets missing"
        )

        return

    url = (
        f"https://api.telegram.org/"
        f"bot{TG_TOKEN}/sendMessage"
    )

    payload = {
        "chat_id": TG_CHAT_ID,
        "text": message
    }

    try:

        response = requests.post(
            url,
            json=payload,
            timeout=30
        )

        print(
            f"Telegram: "
            f"{response.status_code}"
        )

    except Exception as e:

        print(
            f"❌ Telegram error: {e}"
        )


# ==========================================
# TELEGRAM PHOTO
# ==========================================

def send_photo_to_telegram(
    image_bytes,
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
            f"EURUSD_{label}.png",
            image_bytes,
            "image/png"
        )
    }

    payload = {
        "chat_id": TG_CHAT_ID,
        "caption": (
            f"EUR/USD {label}\n"
            f"{datetime.now().strftime('%H:%M:%S')}"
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
            f"📤 {label}: "
            f"{response.status_code}"
        )

    except Exception as e:

        print(
            f"❌ Photo error: {e}"
        )


# ==========================================
# CAPTURE CHART
# ==========================================

async def capture_chart(
    browser,
    interval,
    label
):

    url = (
        "https://www.tradingview.com/chart/"
        f"?symbol={SYMBOL}"
        f"&interval={interval}"
    )

    context = None

    try:

        print(
            f"📸 Capturing EUR/USD {label}..."
        )

        context = (
            await browser.new_context(
                viewport={
                    "width": 1280,
                    "height": 800
                }
            )
        )

        page = await context.new_page()

        await page.goto(
            url,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(
            10000
        )

        try:

            await page.keyboard.press(
                "Escape"
            )

        except:

            pass

        image = await page.screenshot(
            type="png",
            full_page=False
        )

        print(
            f"✅ {label} captured"
        )

        return image

    except Exception as e:

        print(
            f"❌ {label} capture failed:"
        )

        print(e)

        return None

    finally:

        if context:

            await context.close()


# ==========================================
# CAPTURE ALL TIMEFRAMES
# ==========================================

async def capture_all():

    results = []

    async with async_playwright() as p:

        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage"
            ]
        )

        try:

            for tf in TIMEFRAMES:

                image = await capture_chart(
                    browser,
                    tf["interval"],
                    tf["label"]
                )

                if image:

                    results.append(
                        (
                            image,
                            tf["label"]
                        )
                    )

        finally:

            await browser.close()

    return results


# ==========================================
# SAVE IMAGES
# ==========================================

def save_images(
    results
):

    os.makedirs(
        "charts",
        exist_ok=True
    )

    paths = []

    for image, label in results:

        path = (
            f"charts/EURUSD_{label}.png"
        )

        with open(
            path,
            "wb"
        ) as f:

            f.write(image)

        paths.append(
            path
        )

    return paths


# ==========================================
# RUN ONE CYCLE
# ==========================================

def run_cycle(
    cycle
):

    print()
    print("====================================")

    print(
        f"🔥 EUR/USD SCALPING CYCLE #{cycle}"
    )

    print(
        datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    )

    print("====================================")


    # ==================================
    # CAPTURE
    # ==================================

    results = asyncio.run(
        capture_all()
    )


    # ==================================
    # CHECK 4 CHARTS
    # ==================================

    if len(results) != 4:

        message = (
            "⚠️ EUR/USD Scalping\n\n"
            f"Captured {len(results)}/4 charts.\n"
            "Analysis skipped."
        )

        print(message)

        send_telegram_message(
            message
        )

        return


    # ==================================
    # SEND SCREENSHOTS
    # ==================================

    for image, label in results:

        send_photo_to_telegram(
            image,
            label
        )


    # ==================================
    # SAVE SCREENSHOTS
    # ==================================

    image_paths = save_images(
        results
    )


    # ==================================
    # GEMINI
    # ==================================

    print()

    print(
        "🤖 Sending 4 EUR/USD charts to Gemini..."
    )

    try:

        signal = (
            ai_analyzer.analyze_images(
                image_paths
            )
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
    # TELEGRAM SIGNAL
    # ==================================

    message = (
        ai_analyzer.signal_to_telegram(
            signal
        )
    )

    send_telegram_message(
        message
    )


    # ==================================
    # TRADE MANAGER
    # ==================================

    print()

    print(
        "🤖 Passing signal to Trade Manager..."
    )

    try:

        trade_manager.manage_trade(
            signal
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
        "✅ EUR/USD scalping cycle completed"
    )


# ==========================================
# MAIN
# ==========================================

def main():

    print()
    print("======================================")

    print(
        "🚀 EUR/USD AUTO SCALPING ANALYZER"
    )

    print("======================================")

    print(
        "Symbol: EUR/USD"
    )

    print(
        "Timeframes: 1H / 15M / 5M / 1M"
    )

    print(
        "Interval:",
        SCAN_INTERVAL,
        "seconds"
    )

    print(
        "Cycles:",
        MAX_RUNS
    )

    print(
        "======================================"
    )


    for cycle in range(
        1,
        MAX_RUNS + 1
    ):

        try:

            run_cycle(
                cycle
            )

        except Exception as e:

            print(
                f"❌ Cycle error: {e}"
            )

            send_telegram_message(
                "⚠️ Unexpected bot error."
            )


        if cycle < MAX_RUNS:

            print()

            print(
                f"⏳ Waiting "
                f"{SCAN_INTERVAL} seconds..."
            )

            time.sleep(
                SCAN_INTERVAL
            )


    print()

    print(
        "🛑 EUR/USD scalping analyzer finished"
    )


if __name__ == "__main__":

    main()
