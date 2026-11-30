import os
import asyncio
import time
import requests

from datetime import datetime

from playwright.async_api import (
    async_playwright
)

from ai_analyzer import (
    analyze_charts
)


# =========================================================
# SETTINGS
# =========================================================

TG_TOKEN = os.getenv("TG_TOKEN")
TG_CHAT_ID = os.getenv("TG_CHAT_ID")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

SYMBOL = "BITSTAMP:BTCUSD"

TIMEFRAMES = [
    ("D", "1D"),
    ("240", "4H"),
    ("60", "1H"),
    ("15", "15M"),
    ("5", "5M"),
]

# كل 10 دقائق
CYCLE_INTERVAL = 10 * 60

# مدة التشغيل = 6 ساعات
RUN_DURATION = 6 * 60 * 60

USER_AGENT = (
    "Mozilla/5.0 "
    "(Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 "
    "(KHTML, like Gecko) "
    "Chrome/131.0.0.0 "
    "Safari/537.36"
)


# =========================================================
# TELEGRAM - SEND IMAGE
# =========================================================

def send_photo(image, timeframe):

    if not TG_TOKEN:
        print("❌ TG_TOKEN is missing")
        return False

    if not TG_CHAT_ID:
        print("❌ TG_CHAT_ID is missing")
        return False

    url = (
        f"https://api.telegram.org/"
        f"bot{TG_TOKEN}/sendPhoto"
    )

    caption = (
        f"📊 BTCUSD — {timeframe}\n"
        f"🕒 "
        f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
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

            print(
                f"📤 Telegram image OK: "
                f"{timeframe}"
            )

            return True

        print(
            f"❌ Telegram image failed: "
            f"{timeframe}"
        )

        print(response.text[:1000])

    except Exception as e:

        print(
            f"❌ Telegram image error "
            f"{timeframe}: {e}"
        )

    return False


# =========================================================
# TELEGRAM - SEND AI ANALYSIS
# =========================================================

def send_analysis_to_telegram(analysis):

    if not analysis:
        return False

    if not TG_TOKEN or not TG_CHAT_ID:

        print(
            "❌ Telegram credentials missing"
        )

        return False

    url = (
        f"https://api.telegram.org/"
        f"bot{TG_TOKEN}/sendMessage"
    )

    max_length = 4000

    chunks = []

    for i in range(
        0,
        len(analysis),
        max_length
    ):

        chunks.append(
            analysis[
                i:i + max_length
            ]
        )

    print(
        f"📤 Sending AI analysis "
        f"in {len(chunks)} message(s)..."
    )

    for index, chunk in enumerate(
        chunks,
        start=1
    ):

        try:

            response = requests.post(
                url,
                data={
                    "chat_id": TG_CHAT_ID,
                    "text": chunk
                },
                timeout=60
            )

            if response.status_code != 200:

                print(
                    "❌ Telegram AI message failed:"
                )

                print(
                    response.text[:1000]
                )

                return False

            print(
                f"✅ AI message "
                f"{index}/{len(chunks)} sent"
            )

            time.sleep(1)

        except Exception as e:

            print(
                f"❌ Telegram AI error: {e}"
            )

            return False

    return True


# =========================================================
# CAPTURE ONE CHART
# =========================================================

async def capture_chart(
    browser,
    interval,
    timeframe
):

    url = (
        "https://www.tradingview.com/chart/"
        f"?symbol={SYMBOL}"
        f"&interval={interval}"
    )

    # 3 محاولات
    for attempt in range(1, 4):

        context = None
        page = None

        try:

            print()
            print(
                f"📸 {timeframe} "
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

            # فتح TradingView
            await page.goto(
                url,
                wait_until="domcontentloaded",
                timeout=60000
            )

            # انتظار الرسم
            await page.wait_for_timeout(
                12000
            )

            # إغلاق Popup
            try:

                await page.keyboard.press(
                    "Escape"
                )

            except:

                pass

            # فحص الصفحة
            title = await page.title()

            if not title:

                raise Exception(
                    "TradingView title is empty"
                )

            # التقاط الصورة
            image = await page.screenshot(
                type="png",
                full_page=False
            )

            print(
                f"✅ {timeframe} captured"
            )

            return image

        except Exception as e:

            print(
                f"❌ {timeframe} "
                f"attempt {attempt} failed:"
            )

            print(
                str(e)[:1000]
            )

            if attempt < 3:

                print(
                    "🔄 Reopening TradingView..."
                )

                await asyncio.sleep(5)

        finally:

            # إغلاق الصفحة
            try:

                if page:
                    await page.close()

            except:

                pass

            # إغلاق Context
            try:

                if context:
                    await context.close()

            except:

                pass

    print()

    print(
        f"🚫 {timeframe} "
        f"failed after 3 attempts"
    )

    return None


# =========================================================
# CAPTURE ONE FULL CYCLE
# =========================================================

async def run_one_cycle():

    print()
    print("=" * 60)

    print(
        "📸 STARTING NEW CAPTURE CYCLE"
    )

    print(
        datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    )

    print("=" * 60)

    images_for_ai = []

    async with async_playwright() as p:

        browser = None

        try:

            print()
            print(
                "🌐 Starting Chromium..."
            )

            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--disable-blink-features=AutomationControlled"
                ]
            )

            print(
                "✅ Chromium started"
            )

            # =============================================
            # CAPTURE ALL TIMEFRAMES
            # =============================================

            for interval, timeframe in TIMEFRAMES:

                image = await capture_chart(
                    browser,
                    interval,
                    timeframe
                )

                if image:

                    images_for_ai.append(
                        (
                            timeframe,
                            image
                        )
                    )

                    # إرسال الصورة Telegram
                    send_photo(
                        image,
                        timeframe
                    )

                else:

                    print(
                        f"⚠️ {timeframe} "
                        f"was not captured"
                    )

                # فاصل صغير
                await asyncio.sleep(2)

        except Exception as e:

            print()
            print(
                "💥 Browser error:"
            )

            print(
                str(e)[:2000]
            )

        finally:

            try:

                if browser:
                    await browser.close()

            except:

                pass

    # =====================================================
    # AI ANALYSIS
    # =====================================================

    print()
    print(
        f"📊 Captured "
        f"{len(images_for_ai)}/"
        f"{len(TIMEFRAMES)} charts"
    )

    # يجب وجود الفريمات الخمسة
    if len(images_for_ai) == len(TIMEFRAMES):

        print()
        print(
            "🧠 Sending 5 charts to Gemini..."
        )

        try:

            analysis = analyze_charts(
                images_for_ai
            )

            if analysis:

                print()
                print(
                    "✅ Gemini analysis received"
                )

                send_analysis_to_telegram(
                    analysis
                )

            else:

                print(
                    "❌ Gemini returned no analysis"
                )

        except Exception as e:

            print()
            print(
                "💥 Gemini analysis error:"
            )

            print(
                str(e)[:2000]
            )

    else:

        print()
        print(
            "⚠️ AI analysis skipped"
        )

        print(
            "Reason: not all 5 charts "
            "were captured."
        )

    print()
    print(
        "✅ CYCLE FINISHED"
    )


# =========================================================
# MAIN - 6 HOURS LOOP
# =========================================================

async def main():

    print()
    print("=" * 70)

    print(
        "🚀 BTCUSD AI MULTI-TIMEFRAME"
    )

    print(
        "⏱️ RUN MODE: 6 HOURS"
    )

    print(
        "🔁 INTERVAL: 10 MINUTES"
    )

    print(
        datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    )

    print("=" * 70)

    # =====================================================
    # CHECK SECRETS
    # =====================================================

    if not TG_TOKEN:

        print(
            "❌ TG_TOKEN is missing"
        )

        return

    if not TG_CHAT_ID:

        print(
            "❌ TG_CHAT_ID is missing"
        )

        return

    if not GEMINI_API_KEY:

        print(
            "❌ GEMINI_API_KEY is missing"
        )

        return

    # =====================================================
    # START TIMER
    # =====================================================

    started_at = time.monotonic()

    cycle = 0

    while True:

        elapsed_total = (
            time.monotonic()
            - started_at
        )

        # انتهت 6 ساعات
        if elapsed_total >= RUN_DURATION:

            break

        cycle += 1

        cycle_start = time.monotonic()

        print()
        print()
        print("#" * 70)

        print(
            f"🔄 CYCLE #{cycle}"
        )

        remaining_hours = (
            RUN_DURATION
            - elapsed_total
        ) / 3600

        print(
            f"⏳ Remaining: "
            f"{remaining_hours:.2f} hours"
        )

        print("#" * 70)

        # =================================================
        # RUN CAPTURE + AI
        # =================================================

        try:

            await run_one_cycle()

        except Exception as e:

            print()
            print(
                "💥 Unexpected cycle error:"
            )

            print(
                str(e)[:3000]
            )

            print(
                "🔄 The system will continue..."
            )

        # =================================================
        # WAIT UNTIL NEXT 10-MINUTE CYCLE
        # =================================================

        cycle_elapsed = (
            time.monotonic()
            - cycle_start
        )

        sleep_time = (
            CYCLE_INTERVAL
            - cycle_elapsed
        )

        # لا ننتظر إذا استغرق التصوير
        # أكثر من 10 دقائق
        if sleep_time < 0:

            sleep_time = 0

        # فحص مدة الـ6 ساعات
        total_elapsed = (
            time.monotonic()
            - started_at
        )

        if (
            total_elapsed >= RUN_DURATION
        ):

            break

        print()
        print(
            "⏸️ Waiting for next cycle..."
        )

        print(
            f"⏱️ Next cycle in "
            f"{sleep_time / 60:.1f} minutes"
        )

        try:

            await asyncio.sleep(
                sleep_time
            )

        except asyncio.CancelledError:

            print(
                "🛑 Sleep cancelled"
            )

            break

    # =====================================================
    # FINISHED
    # =====================================================

    total_runtime = (
        time.monotonic()
        - started_at
    )

    print()
    print("=" * 70)

    print(
        "🏁 6-HOUR RUN FINISHED"
    )

    print(
        f"🔄 Total cycles: {cycle}"
    )

    print(
        f"⏱️ Runtime: "
        f"{total_runtime / 3600:.2f} hours"
    )

    print(
        datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    )

    print("=" * 70)


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":

    try:

        asyncio.run(
            main()
        )

    except KeyboardInterrupt:

        print()
        print(
            "🛑 Program stopped manually"
        )

    except Exception as e:

        print()
        print(
            "💥 FATAL ERROR:"
        )

        print(
            str(e)[:3000]
    )
