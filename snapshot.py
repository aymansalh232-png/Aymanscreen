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
SCREENSHOT_TIMEOUT = 30000

RETRIES = 3


# ==========================================
# CREATE FOLDER
# ==========================================

CHARTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================
# LOG
# ==========================================

def log(message):

    now = datetime.now().strftime("%H:%M:%S")

    print(f"[{now}] {message}", flush=True)


# ==========================================
# BUILD URL
# ==========================================

def build_chart_url(interval):

    return (
        "https://www.tradingview.com/chart/"
        f"?symbol={SYMBOL}"
        f"&interval={interval}"
    )


# ==========================================
# SAFE CLICK
# ==========================================

def safe_click(page, selector, description):

    try:

        locator = page.locator(selector)

        count = locator.count()

        for index in range(min(count, 5)):

            item = locator.nth(index)

            if item.is_visible(timeout=1000):

                item.click(timeout=2000)

                log(f"Closed: {description}")

                time.sleep(1)

                return True

    except Exception as error:

        log(
            f"Could not close {description}: {error}"
        )

    return False


# ==========================================
# CLEAN TRADINGVIEW PAGE
# ==========================================

def clean_page(page):

    log("Cleaning TradingView page...")

    # محاولة إغلاق النوافذ المنبثقة

    try:

        page.keyboard.press("Escape")

        time.sleep(1)

        page.keyboard.press("Escape")

    except Exception:
        pass

    # أزرار إغلاق الإعلانات والنوافذ

    close_selectors = [

        'button[aria-label="Close"]',

        'button[aria-label="close"]',

        '[role="dialog"] button[aria-label*="Close" i]',

        'button[data-name="close"]',

        '[class*="closeButton"]',

        '[class*="close-button"]'

    ]

    for selector in close_selectors:

        safe_click(
            page,
            selector,
            "popup"
        )

    # ملفات تعريف الارتباط Cookies

    cookie_selectors = [

        "button:has-text(\"Don't allow\")",

        'button:has-text("Reject all")',

        'button:has-text("Reject")',

        'button:has-text("Decline")',

        'button:has-text("رفض الكل")',

        'button:has-text("رفض")'

    ]

    for selector in cookie_selectors:

        if safe_click(
            page,
            selector,
            "cookie banner"
        ):

            break

    # رسائل المساعدة

    help_selectors = [

        'button:has-text("Got it")',

        'button:has-text("OK")',

        'button:has-text("Understood")',

        'button:has-text("فهمت")',

        'button:has-text("حسناً")'

    ]

    for selector in help_selectors:

        safe_click(
            page,
            selector,
            "help message"
        )

    # محاولة أخيرة

    try:

        page.keyboard.press("Escape")

    except Exception:
        pass

    time.sleep(2)

    log("Page cleaning completed.")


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

            log(f"Loading {name} page...")

            response = page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=PAGE_TIMEOUT
            )

            if response:

                log(
                    f"{name} HTTP status: "
                    f"{response.status}"
                )

            log(
                f"Waiting for {name} chart..."
            )

            time.sleep(CHART_WAIT / 1000)

            # تنظيف الصفحة

            clean_page(page)

            # انتظار استقرار الشارت

            log(
                f"Waiting for {name} chart stability..."
            )

            time.sleep(3)

            # التقاط الصورة

            log(
                f"Starting screenshot for {name}..."
            )

            page.screenshot(
                path=str(image_path),
                full_page=False,
                animations="disabled",
                timeout=SCREENSHOT_TIMEOUT
            )

            log(
                f"Screenshot finished for {name}."
            )

            if not image_path.exists():

                raise RuntimeError(
                    "Screenshot file was not created"
                )

            file_size = image_path.stat().st_size

            if file_size < 10000:

                raise RuntimeError(
                    f"Screenshot too small: {file_size} bytes"
                )

            log(
                f"{name} screenshot saved "
                f"({file_size} bytes)"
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

                try:

                    context.close()

                    log(
                        f"{name} context closed."
                    )

                except Exception as error:

                    log(
                        f"Context close warning: {error}"
                    )

        if attempt < RETRIES:

            log(
                f"Retrying {name} in 5 seconds..."
            )

            time.sleep(5)

    raise RuntimeError(
        f"Failed to capture {name} chart "
        f"after {RETRIES} attempts"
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
