import os
import asyncio
import time
import requests

from datetime import datetime

from playwright.async_api import async_playwright

from ai_analyzer import analyze_charts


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
# TELEGRAM - SEND PHOTO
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
                f"📤 Telegram image OK: {timeframe}"
            )

            return True


        print(
            f"❌ Telegram image failed: {timeframe}"
        )

        print(
            response.text[:2000]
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

def send_analysis_to_telegram(analysis):

    if not analysis:

        print(
            "❌ No AI analysis to send"
        )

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


    # Telegram message size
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


    print()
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
                    response.text[:2000]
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


    print()
    print(
        "✅ AI ANALYSIS SENT TO TELEGRAM"
    )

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


    # 3 attempts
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


            # New context
            context = await browser.new_context(

                viewport={
                    "width": 1280,
                    "height": 800
                },

                user_agent=USER_AGENT,

                locale="en-US"

            )


            page = await context.new_page()


            print(
                f"🌐 Opening TradingView {timeframe}..."
            )


            await page.goto(

                url,

                wait_until="domcontentloaded",

                timeout=60000

            )


            # Wait for chart
            await page.wait_for_timeout(
                12000
            )


            # Close popup
            try:

                await page.keyboard.press(
                    "Escape"
                )

            except:

                pass


            # Check title
            title = await page.title()


            if not title:

                raise Exception(
                    "TradingView title is empty"
                )


            print(
                f"📊 TradingView loaded: {timeframe}"
            )


            # Screenshot
            image = await page.screenshot(

                type="png",

                full_page=False

            )


            if not image:

                raise Exception(
                    "Screenshot is empty"
                )


            print(
                f"✅ {timeframe} captured"
            )


            return image


        except Exception as e:

            print()
            print(
                f"❌ {timeframe} "
                f"attempt {attempt} failed:"
            )

            print(
                str(e)[:2000]
            )


            if attempt < 3:

                print(
                    "🔄 Reopening TradingView..."
                )

                await asyncio.sleep(5)


        finally:

            # Close page
            try:

                if page:

                    await page.close()

            except:

                pass


            # Close context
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
    print("🚀 BTCUSD AI MULTI-TIMEFRAME SYSTEM")
    print("=" * 60)

    print(
        datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    )

    print("=" * 60)


    # =====================================================
    # CHECK TELEGRAM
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


    # =====================================================
    # CHECK GEMINI
    # =====================================================

    if not os.getenv(
        "GEMINI_API_KEY"
    ):

        print(
            "❌ GEMINI_API_KEY is missing"
        )

        return


    print()
    print(
        "✅ Telegram credentials found"
    )

    print(
        "✅ Gemini API key found"
    )


    # =====================================================
    # IMAGES FOR GEMINI
    # =====================================================

    images_for_ai = []


    # =====================================================
    # PLAYWRIGHT
    # =====================================================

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
            # CAPTURE ALL 5 TIMEFRAMES
            # =================================================

            for interval, timeframe in TIMEFRAMES:

                image = await capture_chart(

                    browser,

                    interval,

                    timeframe

                )


                if image:

                    # Save image for Gemini
                    images_for_ai.append(

                        (
                            timeframe,
                            image
                        )

                    )


                    # Send image to Telegram
                    send_photo(

                        image,

                        timeframe

                    )


                else:

                    print(
                        f"⚠️ {timeframe} "
                        f"was not captured"
                    )


                await asyncio.sleep(2)


        except Exception as e:

            print()
            print(
                "💥 Browser error:"
            )

            print(
                str(e)[:3000]
            )


        finally:

            try:

                if browser:

                    await browser.close()

            except:

                pass


    # =====================================================
    # RESULTS
    # =====================================================

    print()
    print("=" * 60)

    print(
        f"📊 Charts captured: "
        f"{len(images_for_ai)}/5"
    )

    print("=" * 60)


    # =====================================================
    # GEMINI ANALYSIS
    # =====================================================

    if len(images_for_ai) == 5:

        print()
        print(
            "🧠 Sending all 5 charts to Gemini..."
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

            print("=" * 60)


            # Send AI result
            send_analysis_to_telegram(
                analysis
            )


        else:

            print()
            print(
                "❌ Gemini analysis failed"
            )


            # Send failure notification
            send_analysis_to_telegram(

                "❌ Gemini لم يتمكن من تحليل الصور.\n"
                "راجع سجل GitHub Actions لمعرفة الخطأ."

            )


    else:

        print()
        print(
            "⚠️ AI analysis skipped."
        )

        print(
            "Reason: not all 5 charts were captured."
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

        print()
        print(
            "💥 Fatal error:"
        )

        print(
            str(e)
            )
