import os
import asyncio
import time
import json
import requests
import traceback

from datetime import datetime

from playwright.async_api import (
    async_playwright
)

import ai_analyzer
import trade_manager


# ============================================================
# TELEGRAM
# ============================================================

TG_TOKEN = os.getenv("TG_TOKEN")
TG_CHAT_ID = os.getenv("TG_CHAT_ID")


# ============================================================
# EUR/USD
# ============================================================

SYMBOL = "FX:EURUSD"


# ============================================================
# SETTINGS
# ============================================================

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


# ============================================================
# TIMEFRAMES
# ============================================================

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


# ============================================================
# TELEGRAM MESSAGE
# ============================================================

def send_telegram_message(message):

    if not TG_TOKEN or not TG_CHAT_ID:

        print(
            "⚠️ Telegram secrets missing"
        )

        return False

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
            f"Telegram message: "
            f"{response.status_code}"
        )

        if response.status_code != 200:

            print(
                "Telegram response:"
            )

            print(
                response.text[:1000]
            )

            return False

        return True

    except Exception as e:

        print(
            f"❌ Telegram error: "
            f"{type(e).__name__}: {e}"
        )

        return False


# ============================================================
# TELEGRAM PHOTO
# ============================================================

def send_photo_to_telegram(
    image_bytes,
    label
):

    if not TG_TOKEN or not TG_CHAT_ID:

        print(
            "⚠️ Telegram secrets missing"
        )

        return False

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
            f"📤 Telegram photo {label}: "
            f"{response.status_code}"
        )

        if response.status_code != 200:

            print(
                f"❌ Telegram photo response "
                f"{label}:"
            )

            print(
                response.text[:1000]
            )

            return False

        return True

    except Exception as e:

        print(
            f"❌ Photo error {label}: "
            f"{type(e).__name__}: {e}"
        )

        return False


# ============================================================
# CAPTURE CHART
# ============================================================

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

        context = await browser.new_context(
            viewport={
                "width": 1280,
                "height": 800
            }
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

        except Exception:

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

        print(
            f"{type(e).__name__}: {e}"
        )

        return None

    finally:

        if context:

            try:

                await context.close()

            except Exception:

                pass


# ============================================================
# CAPTURE ALL TIMEFRAMES
# ============================================================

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

            try:

                await browser.close()

            except Exception:

                pass

    # ============================================================
# SAVE IMAGES
# ============================================================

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

        try:

            with open(
                path,
                "wb"
            ) as f:

                f.write(image)

            paths.append(
                path
            )

        except Exception as e:

            print(
                f"❌ Failed to save "
                f"{label}: "
                f"{type(e).__name__}: {e}"
            )

    return paths


# ============================================================
# SAFE ERROR REPORT
# ============================================================

def report_error(
    title,
    error,
    send_telegram=True
):

    error_type = type(error).__name__

    error_message = str(error)

    print()
    print("====================================")
    print(f"❌ {title}")
    print("====================================")
    print(
        f"Error type: {error_type}"
    )
    print(
        f"Error message: {error_message}"
    )

    print()
    print("Traceback:")

    traceback.print_exc()

    if send_telegram:

        telegram_text = (
            f"⚠️ {title}\n\n"
            f"Type: {error_type}\n"
            f"Error: {error_message}"
        )

        send_telegram_message(
            telegram_text[:4000]
        )


# ============================================================
# RUN ONE CYCLE
# ============================================================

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


    # ========================================================
    # CAPTURE
    # ========================================================

    print()
    print(
        "📸 Starting chart capture..."
    )

    try:

        results = asyncio.run(
            capture_all()
        )

    except Exception as e:

        report_error(
            "Chart capture failed",
            e
        )

        return


    # ========================================================
    # CHECK CHARTS
    # ========================================================

    print()
    print(
        f"📊 Captured "
        f"{len(results)}/4 charts"
    )

    if len(results) != 4:

        message = (
            "⚠️ EUR/USD Scalping\n\n"
            f"Captured {len(results)}/4 charts.\n"
            "Gemini analysis skipped."
        )

        print(message)

        send_telegram_message(
            message
        )

        return


    # ========================================================
    # SEND SCREENSHOTS
    # ========================================================

    print()
    print(
        "📤 Sending charts to Telegram..."
    )

    telegram_photo_errors = 0

    for image, label in results:

        ok = send_photo_to_telegram(
            image,
            label
        )

        if not ok:

            telegram_photo_errors += 1

    print(
        f"📤 Telegram photo errors: "
        f"{telegram_photo_errors}/4"
    )


    # ========================================================
    # SAVE SCREENSHOTS
    # ========================================================

    print()
    print(
        "💾 Saving screenshots..."
    )

    try:

        image_paths = save_images(
            results
        )

    except Exception as e:

        report_error(
            "Saving screenshots failed",
            e
        )

        return


    if len(image_paths) != 4:

        error = RuntimeError(
            f"Only {len(image_paths)}/4 "
            f"images were saved."
        )

        report_error(
            "Image preparation failed",
            error
        )

        return


    # ========================================================
    # GEMINI
    # ========================================================

    print()
    print(
        "🤖 Sending 4 EUR/USD charts "
        "to Gemini..."
    )

    try:

        signal = ai_analyzer.analyze_images(
            image_paths
        )

        print()
        print(
            "✅ Gemini analysis received"
        )

        print(
            "Signal object:"
        )

        try:

            print(
                json.dumps(
                    signal,
                    indent=2,
                    ensure_ascii=False
                )
            )

        except Exception:

            print(signal)

    except Exception as e:

        report_error(
            "Gemini analysis failed",
            e
        )

        return


    # ========================================================
    # TELEGRAM SIGNAL
    # ========================================================

    print()
    print(
        "📨 Formatting Gemini signal..."
    )

    try:

        message = (
            ai_analyzer.signal_to_telegram(
                signal
            )
        )

        print()
        print(
            "📨 Telegram signal:"
        )

        print(message)

    except Exception as e:

        report_error(
            "Signal formatting failed",
            e
        )

        return


    # ========================================================
    # SEND SIGNAL
    # ========================================================

    print()
    print(
        "📤 Sending analysis to Telegram..."
    )

    try:

        ok = send_telegram_message(
            message
        )

        if not ok:

            print(
                "⚠️ Telegram analysis "
                "message was not delivered."
            )

    except Exception as e:

        report_error(
            "Sending analysis to Telegram failed",
            e
        )

        return


    # ========================================================
    # TRADE MANAGER
    # ========================================================

    print()
    print(
        "🤖 Passing signal "
        "to Trade Manager..."
    )

    try:

        trade_manager.manage_trade(
            signal
        )

        print(
            "✅ Trade Manager completed"
        )

    except Exception as e:

        report_error(
            "Trade Manager failed",
            e
        )

        return


    # ========================================================
    # COMPLETE
    # ========================================================

    print()
    print(
        "===================================="
    )

    print(
        "✅ EUR/USD scalping cycle completed"
    )

    print(
        "===================================="
    )
    return results
    # ============================================================
# MAIN
# ============================================================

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

    print()

    for cycle in range(
        1,
        MAX_RUNS + 1
    ):

        try:

            run_cycle(
                cycle
            )

        except Exception as e:

            # =================================================
            # IMPORTANT
            # لا نخفي الخطأ الحقيقي
            # =================================================

            report_error(
                "Unexpected bot error",
                e
            )

        # =====================================================
        # WAIT
        # =====================================================

        if cycle < MAX_RUNS:

            print()

            print(
                f"⏳ Waiting "
                f"{SCAN_INTERVAL} seconds..."
            )

            try:

                time.sleep(
                    SCAN_INTERVAL
                )

            except KeyboardInterrupt:

                print()
                print(
                    "🛑 Bot stopped by user."
                )

                return


    print()
    print(
        "🛑 EUR/USD scalping analyzer finished"
    )


# ============================================================
# START
# ============================================================

if __name__ == "__main__":

    main()
