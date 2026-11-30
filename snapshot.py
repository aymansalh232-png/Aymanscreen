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

SYMBOL = "BITSTAMP:BTCUSD"

TIMEFRAMES = [
    ("D", "1D"),
    ("240", "4H"),
    ("60", "1H"),
    ("15", "15M"),
    ("5", "5M"),
]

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

def send_photo(
    image,
    timeframe
):

    if not TG_TOKEN:
        print(
            "❌ TG_TOKEN is missing"
        )
        return False

    if not TG_CHAT_ID:
        print(
            "❌ TG_CHAT_ID is missing"
        )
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

        print(
            response.text[:1000]
        )

    except Exception as e:

        print(
            f"❌ Telegram image error "
            f"{timeframe}: {e}"
        )

    return False


# =========================================================
# TELEGRAM - SEND AI ANALYSIS
# =========================================================

def send_analysis_to_telegram(
    analysis
):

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

    # Telegram لا يسمح برسالة ضخمة جدًا
    # نقسم التحليل إلى أجزاء.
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
    for attempt in range(
        1,
        4
    ):

        context = None
        page = None

        try:

            print()
            print(
                f"📸 {timeframe} "
                f"attempt {attempt}/3"
            )

            # Context جديد في كل محاولة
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

            # إغلاق أي Popup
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

            # Screenshot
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

                await asyncio.sleep(
                    5
                )

        finally:

            # إغلاق الصفحة
            try:

                if page:
                    await page.close()

            except:
                pass

            # إغلاق الـ Context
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
# MAIN
# =========================================================

async def main():

    print()
    print("=" * 60)
    print(
        "🚀 BTCUSD AI MULTI-TIMEFRAME SYSTEM"
    )
    print(
        datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    )
    print("=" * 60)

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

    if not os.getenv(
        "GEMINI_API_KEY"
    ):

        print(
            "❌ GEMINI_API_KEY is missing"
        )

        return

    # =====================================================
    # START PLAYWRIGHT
    # =====================================================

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

            # =================================================
            # CAPTURE ALL TIMEFRAMES
            # =================================================

            for interval, timeframe in TIMEFRAMES:

                image = await capture_chart(
                    browser,
                    interval,
                    timeframe
                )

                if image:

                    # نخزن الصورة للـAI
                    images_for_ai.append(
                        (
                            timeframe,
                            image
                        )
                    )

                    # إرسال الصورة إلى Telegram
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
                await asyncio.sleep(
                    2
                )

        except Exception as e:

            print()
            print(
                f"💥 Browser error:"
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
    # CHECK IMAGES
    # =====================================================

    print()
    print("=" * 60)

    print(
        f"📊 Charts captured: "
        f"{len(images_for_ai)}/5"
    )

    print("=" * 60)

    # =====================================================
    # AI ANALYSIS
    # =====================================================

    if len(images_for_ai) == 5:

        print()
        print(
            "🧠 Sending all 5 charts "
            "to Gemini..."
        )

        analysis = analyze_charts(
            images_for_ai
        )

        if analysis:

            print()
            print("=" * 60)
            print(
                "🧠 GEMINI ANALYSIS"
            )
            print("=" * 60)

            print(
                analysis
            )

            print()
            print(
                "=" * 60
            )

            # إرسال التحليل إلى Telegram
            send_analysis_to_telegram(
                analysis
            )

        else:

            print(
                "❌ Gemini analysis failed"
            )

    else:

        print()
        print(
            "⚠️ AI analysis skipped."
        )

        print(
            "Reason: not all 5 charts "
            "were captured."
        )

    print()
    print("=" * 60)
    print(
        "🏁 CYCLE FINISHED"
    )
    print("=" * 60)


# =========================================================
# START
# =========================================================

if __name__ == "__main__":

    try:

        asyncio.run(
            main()
        )

    except KeyboardInterrupt:

        print(
            "🛑 Stopped by user"
        )

    except Exception as e:

        print(
            "💥 Fatal error:"
        )

        print(
            str(e)
        )
