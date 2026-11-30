import os
import asyncio
import requests
from datetime import datetime
from playwright.async_api import async_playwright


TG_TOKEN = os.getenv("TG_TOKEN")
TG_CHAT_ID = os.getenv("TG_CHAT_ID")

SYMBOL = "BITSTAMP:BTCUSD"

TIMEFRAMES = [
    ("D", "Daily"),
    ("240", "4H"),
    ("60", "1H"),
    ("15", "15m"),
    ("5", "5m"),
]

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


async def open_tradingview(browser):
    context = await browser.new_context(
        viewport={"width": 1280, "height": 800},
        user_agent=USER_AGENT,
        locale="en-US",
        timezone_id="UTC",
    )

    page = await context.new_page()

    return context, page


async def capture_chart(browser, interval, label):

    url = (
        "https://www.tradingview.com/chart/"
        f"?symbol={SYMBOL}&interval={interval}"
    )

    for attempt in range(1, 4):

        context = None
        page = None

        try:
            print(f"\n📸 {label} attempt {attempt}/3")

            context, page = await open_tradingview(browser)

            await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            # نعطي TradingView وقتًا كافيًا لرسم الشارت
            await page.wait_for_timeout(12000)

            await page.keyboard.press("Escape")

            # تأكد أن الصفحة فعلاً تحتوي على TradingView
            title = await page.title()

            if not title:
                raise Exception("TradingView page title is empty")

            screenshot = await page.screenshot(
                type="png",
                full_page=False
            )

            print(f"✅ {label} captured")

            return screenshot

        except Exception as e:

            print(
                f"❌ {label} failed on attempt "
                f"{attempt}: {e}"
            )

            if attempt < 3:
                print("🔄 Closing and reopening TradingView...")
                await asyncio.sleep(5)

        finally:

            try:
                if page:
                    await page.close()
            except:
                pass

            try:
                if context:
                    await context.close()
            except:
                pass

    print(f"🚫 Could not capture {label}")

    return None


def send_telegram(image_data, label):

    if not TG_TOKEN or not TG_CHAT_ID:
        print("❌ Telegram secrets are missing")
        return False

    api = (
        f"https://api.telegram.org/bot"
        f"{TG_TOKEN}/sendPhoto"
    )

    caption = (
        f"📊 BTCUSD\n"
        f"⏱ {label}\n"
        f"🕒 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )

    try:

        response = requests.post(
            api,
            data={
                "chat_id": TG_CHAT_ID,
                "caption": caption
            },
            files={
                "photo": (
                    f"BTCUSD_{label}.png",
                    image_data,
                    "image/png"
                )
            },
            timeout=60
        )

        if response.status_code == 200:
            print(f"📤 Telegram OK: {label}")
            return True

        print(
            f"❌ Telegram error {label}: "
            f"{response.status_code}"
        )

        return False

    except Exception as e:

        print(f"❌ Telegram exception: {e}")

        return False


async def capture_cycle():

    print("\n" + "=" * 50)
    print("🚀 NEW BTCUSD CAPTURE CYCLE")
    print(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 50)

    if not TG_TOKEN:
        print("❌ TG_TOKEN missing")
        return

    if not TG_CHAT_ID:
        print("❌ TG_CHAT_ID missing")
        return

    async with async_playwright() as p:

        browser = None

        try:

            print("🌐 Starting Chromium...")

            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--disable-blink-features=AutomationControlled",
                ]
            )

            print("✅ Chromium started")

            for interval, label in TIMEFRAMES:

                image = await capture_chart(
                    browser,
                    interval,
                    label
                )

                if image:

                    send_telegram(
                        image,
                        label
                    )

                    await asyncio.sleep(2)

                else:

                    print(
                        f"⚠️ Skipping Telegram for {label}"
                    )

                await asyncio.sleep(2)

        except Exception as e:

            print(f"💥 Browser/cycle error: {e}")

        finally:

            try:
                if browser:
                    await browser.close()
            except:
                pass

    print("\n🏁 Capture cycle finished")


async def main():

    await capture_cycle()


if __name__ == "__main__":

    try:
        asyncio.run(main())

    except KeyboardInterrupt:

        print("🛑 Stopped")

    except Exception as e:

        print(f"💥 Fatal error: {e}")
