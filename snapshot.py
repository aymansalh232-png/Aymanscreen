import os
import time
from pathlib import Path
from datetime import datetime

from playwright.sync_api import (
    sync_playwright,
    TimeoutError as PlaywrightTimeoutError
)


# ==========================================
# SETTINGS
# ==========================================

SYMBOL = "OANDA:EURUSD"

TIMEFRAMES = {
    "1H": "60",
    "15M": "15",
    "5M": "5",
    "1M": "1"
}

CHARTS_DIR = Path("charts")

PAGE_TIMEOUT = 60000
CHART_WAIT = 12000

RETRIES = 3


# ==========================================
# CREATE FOLDER
# ==========================================

CHARTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================
# PRINT LOG
# ==========================================

def log(message):

    now = datetime.now().strftime("%H:%M:%S")

    print(f"[{now}] {message}", flush=True)


# ==========================================
# BUILD TRADINGVIEW URL
# ==========================================

def build_chart_url(interval):

    return (
        "https://www.tradingview.com/chart/"
        f"?symbol={SYMBOL}"
        f"&interval={interval}"
    )
    # ==========================================
# CAPTURE ONE TIMEFRAME
# ==========================================

def capture_timeframe(browser, name, interval):

    image_path = CHARTS_DIR / f"EURUSD_{name}.png"

    url = build_chart_url(interval)

    for attempt in range(1, RETRIES + 1):

        context = None

        try:

            log(
                f"Opening {name} chart "
                f"(attempt {attempt}/{RETRIES})"
            )

            context = browser.new_context(
                viewport={
                    "width": 1600,
                    "height": 1000
                },
                device_scale_factor=1
            )

            page = context.new_page()

            page.set_default_timeout(PAGE_TIMEOUT)

            page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=PAGE_TIMEOUT
            )

            log(f"Waiting for {name} chart...")

            time.sleep(CHART_WAIT)

            page.screenshot(
                path=str(image_path),
                full_page=False,
                animations="disabled"
            )

            if not image_path.exists():

                raise RuntimeError(
                    "Screenshot file was not created"
                )

            if image_path.stat().st_size < 10000:

                raise RuntimeError(
                    "Screenshot file is unexpectedly small"
                )

            log(
                f"{name} screenshot saved "
                f"({image_path.stat().st_size} bytes)"
            )

            return str(image_path)

        except PlaywrightTimeoutError as error:

            log(
                f"{name} timeout: {error}"
            )

        except Exception as error:

            log(
                f"{name} capture error: {error}"
            )

        finally:

            if context is not None:

                context.close()

        if attempt < RETRIES:

            time.sleep(5)

    raise RuntimeError(
        f"Failed to capture {name} chart after {RETRIES} attempts"
    )
    # ==========================================
# CAPTURE ALL TIMEFRAMES
# ==========================================

def capture_all_timeframes(browser):

    log("=" * 50)
    log("STARTING EURUSD CHART CAPTURE")
    log("=" * 50)

    captured_images = {}

    for name, interval in TIMEFRAMES.items():

        image_path = capture_timeframe(
            browser,
            name,
            interval
        )

        captured_images[name] = image_path

    log("=" * 50)
    log("ALL CHARTS CAPTURED SUCCESSFULLY")
    log("=" * 50)

    for name, path in captured_images.items():

        log(f"{name}: {path}")

    return captured_images
    # ==========================================
# MAIN
# ==========================================

def main():

    log("AYMANSCREEN STARTED")

    with sync_playwright() as playwright:

        browser = playwright.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu"
            ]
        )

        try:

            images = capture_all_timeframes(browser)

            log("")
            log("CAPTURE TEST COMPLETED")

            log(
                f"Total images: {len(images)}"
            )

            log(
                "Images are saved in the charts folder."
            )

        finally:

            browser.close()


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:

        main()

    except Exception as error:

        log(f"FATAL ERROR: {error}")

        raise
    
    
