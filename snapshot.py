import os
import asyncio
import requests
from datetime import datetime
from playwright.async_api import async_playwright


# =========================
# SETTINGS
# =========================

TG_TOKEN = os.getenv("TG_TOKEN")
TG_CHAT_ID = os.getenv("TG_CHAT_ID")

SYMBOL = "BITSTAMP:BTCUSD"

TIMEFRAMES = [
    ("D", "1D"),
    ("240", "4H"),
    ("60", "1H"),
    ("15", "15M"),
    ("5", "5M"),
]

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)


# =========================
# TELEGRAM
# =========================

def send_telegram(image, timeframe):

    if not TG_TOKEN or not TG_CHAT_ID:
        print("❌ Telegram secrets are missing")
        return False

    url = f"https://api.telegram.org/bot{TG_TOKEN}/sendPhoto"

    caption = (
        f"📊 BTCUSD — {timeframe}\n"
        f"🕒 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )

    try:
        response = requests.post(
            url,
            data={
                "chat_id": TG_CHAT_ID,
                "caption": caption
            },
            files={
                "photo": (
                    f"BTCUSD_{timeframe}.png",
                    image,
                    "image/png"
                )
            },
            timeout=60
        )

        if response.status_code == 200:
            print(f"✅ Telegram sent: {timeframe}")
            return True

        print(
            f"❌ Telegram failed: {timeframe} "
            f"{response.status_code}"
        )

    except Exception as e:
        print(f"❌ Telegram exception: {e}")

    return False


# =========================
# CAPTURE
# =========================

async def capture_chart(browser, interval, timeframe):

    url = (
        f"https://www.tradingview.com/chart/"
        f"?symbol={SYMBOL}&interval={interval}"
    )

    # 3 محاولات لكل فريم
    for attempt in range(1, 4):

        context = None
        page = None

        try:

            print(
                f"\n📸 {timeframe} "
                f"attempt {attempt}/3"
            )

            context = await browser.new_context(
                viewport={
                    "width": 1280,
                    "height": 800
                },
                user_agent=USER_AGENT,
                locale="en-US"
            )

            page = await context.new_page()

            await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            # انتظار تحميل الشارت
            await page.wait_for_timeout(12000)

            # إغلاق أي popup
            try:
                await page.keyboard.press("Escape")
            except:
                pass

            # تأكيد أن الصفحة موجودة
            title = await page.title()

            if not title:
                raise Exception(
                    "TradingView title is empty"
                )

            # Screenshot
            image = await page.screenshot(
                type="png",
                full_page=False
            )

            print(f"✅ Captured {timeframe}")

            return image

        except Exception as e:

            print(
                f"❌ {timeframe} failed: {e}"
            )

            if attempt < 3:

                print(
                    "🔄 Reopening TradingView..."
                )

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

    print(
        f"🚫 Failed permanently: {timeframe}"
    )

    return None


# =========================
# MAIN
# =========================

async def main():

    print("=" * 55)
    print("🚀 BTCUSD SCREENSHOT CYCLE")
    print(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 55)

    if not TG_TOKEN:
        print("❌ TG_TOKEN not found")
        return

    if not TG_CHAT_ID:
        print("❌ TG_CHAT_ID not found")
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
                    "--disable-blink-features=AutomationControlled"
                ]
            )

            print("✅ Chromium started")

            successful = 0

            # =========================
            # 1D → 4H → 1H → 15M → 5M
            # =========================

            for interval, timeframe in TIMEFRAMES:

                image = await capture_chart(
                    browser,
                    interval,
                    timeframe
                )

                if image:

                    # محاولة إرسال الصورة مرتين
                    sent = False

                    for send_attempt in range(1, 3):

                        print(
                            f"📤 Sending {timeframe} "
                            f"attempt {send_attempt}/2"
                        )

                        if send_telegram(
                            image,
                            timeframe
                        ):
                            sent = True
                            successful += 1
                            break

                        await asyncio.sleep(5)

                    if not sent:
                        print(
                            f"⚠️ Could not send {timeframe}"
                        )

                await asyncio.sleep(2)

            print()
            print("=" * 55)
            print(
                f"🏁 Finished: "
                f"{successful}/5 images sent"
            )
            print("=" * 55)

        except Exception as e:

            print(f"💥 Main error: {e}")

        finally:

            try:
                if browser:
                    await browser.close()
            except:
                pass


if __name__ == "__main__":

    try:
        asyncio.run(main())

    except Exception as e:

        print(f"💥 Fatal error: {e}")
