import os
import base64
import requests
import time


# =========================================================
# SETTINGS
# =========================================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# نموذج حديث بدل gemini-2.5-flash
MODEL = "gemini-3.5-flash-lite"

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/"
    f"models/{MODEL}:generateContent"
)


# =========================================================
# ANALYSIS PROMPT
# =========================================================

ANALYSIS_PROMPT = """

أنت محلل مالي محترف ومتقدم ومتخصص في:

ICT
SMC
Price Action
Classical Technical Analysis
Multi-Timeframe Analysis

أمامك خمس صور لنفس سوق BTCUSD:

1D
4H
1H
15M
5M

مهمتك إنشاء تحليل واحد متكامل يربط جميع الفريمات.

لا تحلل كل صورة كأنها سوق منفصل.

الفريمات الكبيرة تحدد السياق العام،
والفريمات الصغيرة تستخدم للتأكيد والتوقيت.

==================================================
1. MULTI-TIMEFRAME
==================================================

حلل بالترتيب:

1D
4H
1H
15M
5M

أعطِ أولوية للفريمات الكبيرة.

حدد:

- الاتجاه العام
- Market Structure
- HH
- HL
- LH
- LL
- BOS
- CHoCH
- مناطق السيولة
- مناطق الانعكاس المحتملة

إذا كانت الفريمات الصغيرة تعارض الفريمات الكبيرة،
حدد هل هي:

تصحيح

أم

تغيير اتجاه حقيقي.

==================================================
2. ICT
==================================================

ابحث عندما تكون واضحة في الصور عن:

Market Structure
BOS
CHoCH
Liquidity
Buy Side Liquidity
Sell Side Liquidity
Liquidity Sweep
Stop Hunt
Fair Value Gap
Imbalance
Order Block
Breaker Block
Mitigation
Displacement
Premium
Discount
Dealing Range

لا تفترض وجود أي عنصر إذا لم يكن واضحًا.

==================================================
3. SMC
==================================================

حلل:

Higher High
Higher Low
Lower High
Lower Low
BOS
CHoCH
Order Blocks
FVG
Liquidity
Supply
Demand
Institutional Areas

اذكر أقوى مناطق SMC الظاهرة.

==================================================
4. CLASSICAL ANALYSIS
==================================================

حلل:

Trend
Support
Resistance
Breakout
Breakdown
Retest
Rejection
Consolidation
Range
Momentum
Candlestick behavior
Trend channel إذا كان واضحًا

==================================================
5. PRICE ACTION
==================================================

حلل:

- قوة الشموع
- الرفض
- الاختراق
- الكسر
- إعادة الاختبار
- الزخم
- القمم والقيعان
- سلوك السعر حول السيولة

==================================================
6. BULLISH SCENARIO
==================================================

اشرح السيناريو الصاعد.

حدد ما الذي يجب أن يحدث حتى يصبح BUY منطقيًا.

لا تعتبر وجود شمعة صاعدة وحدها سببًا للشراء.

==================================================
7. BEARISH SCENARIO
==================================================

اشرح السيناريو الهابط.

حدد ما الذي يجب أن يحدث حتى يصبح SELL منطقيًا.

==================================================
8. BEST SCENARIO
==================================================

اختر:

BUY

SELL

WAIT

يجب أن يكون الاختيار مبنيًا على توافق:

ICT
+
SMC
+
Price Action
+
Classical
+
Multi-Timeframe

إذا لم توجد أفضلية واضحة:

WAIT

==================================================
9. ENTRY LOGIC
==================================================

لا تعطِ دخولًا عشوائيًا.

اشرح شروط تأكيد الدخول.

مثال:

Liquidity sweep
+
Displacement
+
BOS / CHoCH
+
Retest
+
MTF confirmation

لكن لا تفترض تحققها إذا لم تظهر في الصور.

==================================================
10. INVALIDATION
==================================================

ما الذي يلغي السيناريو المفضل؟

==================================================
11. TARGET AREAS
==================================================

حدد مناطق الأهداف إذا كانت واضحة.

لا تخترع أسعارًا.

إذا لم يكن السعر واضحًا:

"غير واضح من الصورة"

==================================================
12. CONFLUENCE SCORE
==================================================

أعطِ درجة من:

0 إلى 100

وتكون مبنية على:

ICT
SMC
Price Action
Classical
Multi-Timeframe

==================================================
13. RISK
==================================================

اذكر:

- التعارض بين الفريمات
- ضعف الإشارة
- احتمال fake breakout
- مناطق السيولة
- الأخبار أو المخاطر الظاهرة إن وجدت

==================================================
14. FINAL VERDICT
==================================================

أعطِ خلاصة قصيرة وواضحة.

ممنوع اختراع بيانات غير موجودة في الصور.

ممنوع ضمان نتيجة الصفقة.

إذا كانت الصور غير كافية، قل بوضوح:

"البيانات غير كافية للتحليل".

اكتب باللغة العربية.

"""


# =========================================================
# IMAGE → BASE64
# =========================================================

def image_to_base64(image_bytes):

    return base64.b64encode(
        image_bytes
    ).decode("utf-8")


# =========================================================
# ANALYZE CHARTS
# =========================================================

def analyze_charts(images):

    if not GEMINI_API_KEY:

        print("❌ GEMINI_API_KEY is missing")

        return None


    if not images:

        print("❌ No chart images available")

        return None


    print()
    print("=" * 60)
    print("🧠 GEMINI START")
    print("=" * 60)

    print(f"Model: {MODEL}")
    print(f"Charts received: {len(images)}")

    parts = []


    # =====================================================
    # PROMPT
    # =====================================================

    parts.append({
        "text": ANALYSIS_PROMPT
    })


    # =====================================================
    # ADD ALL IMAGES
    # =====================================================

    for timeframe, image_bytes in images:

        print(f"🖼️ Adding {timeframe} chart...")

        parts.append({

            "text": (
                "\n\n"
                "====================================\n"
                f"TIMEFRAME: {timeframe}\n"
                "===================================="
            )

        })


        parts.append({

            "inline_data": {

                "mime_type": "image/png",

                "data": image_to_base64(
                    image_bytes
                )

            }

        })


    # =====================================================
    # FINAL INSTRUCTION
    # =====================================================

    parts.append({

        "text": """

ابدأ التحليل الآن.

هذه الصور الخمس لنفس BTCUSD.

يجب ربط:

1D → 4H → 1H → 15M → 5M

الفريمات الكبيرة تحدد الاتجاه والسياق.

الفريمات الصغيرة تستخدم للتأكيد والتوقيت.

لا تخترع أسعارًا أو مناطق غير واضحة.

إذا لم توجد فرصة واضحة اختر WAIT.

"""

    })


    # =====================================================
    # REQUEST
    # =====================================================

    payload = {

        "contents": [

            {

                "role": "user",

                "parts": parts

            }

        ],

        "generationConfig": {

            "temperature": 0.15,

            "maxOutputTokens": 7000

        }

    }


    headers = {

        "Content-Type": "application/json",

        "x-goog-api-key": GEMINI_API_KEY

    }


    # =====================================================
    # RETRY
    # =====================================================

    for attempt in range(1, 4):

        print()
        print(
            f"🧠 Gemini request "
            f"{attempt}/3"
        )

        try:

            response = requests.post(

                GEMINI_URL,

                headers=headers,

                json=payload,

                timeout=180

            )


            print(
                f"Gemini HTTP: "
                f"{response.status_code}"
            )


            # =================================================
            # SUCCESS
            # =================================================

            if response.status_code == 200:

                data = response.json()

                candidates = data.get(
                    "candidates",
                    []
                )


                if not candidates:

                    print(
                        "❌ Gemini returned no candidates"
                    )

                else:

                    content = candidates[0].get(
                        "content",
                        {}
                    )


                    response_parts = content.get(
                        "parts",
                        []
                    )


                    result = "\n".join(

                        part.get(
                            "text",
                            ""
                        )

                        for part in response_parts

                        if part.get("text")

                    )


                    if result.strip():

                        print()
                        print("=" * 60)
                        print("✅ GEMINI ANALYSIS RECEIVED")
                        print("=" * 60)

                        return result


                    print(
                        "❌ Gemini response was empty"
                    )


            # =================================================
            # ERROR
            # =================================================

            else:

                print()
                print("❌ GEMINI API ERROR")
                print("-" * 60)

                print(
                    response.text[:5000]
                )

                print("-" * 60)


                # 429 = quota
                # 503 = temporary overload

                if response.status_code == 429:

                    print(
                        "⚠️ Gemini quota/rate limit reached."
                    )

                    if attempt < 3:

                        print(
                            "⏳ Waiting 30 seconds..."
                        )

                        time.sleep(30)


                elif response.status_code == 503:

                    print(
                        "⚠️ Gemini service temporarily unavailable."
                    )

                    if attempt < 3:

                        print(
                            "⏳ Waiting 20 seconds..."
                        )

                        time.sleep(20)


                elif response.status_code == 404:

                    print()
                    print(
                        "❌ MODEL NOT FOUND / 404"
                    )

                    print(
                        f"Requested model: {MODEL}"
                    )

                    print(
                        "Check Gemini model availability "
                        "for this project."
                    )

                    # 404 غالبًا لن يتغير بإعادة المحاولة
                    break


                elif response.status_code == 400:

                    print(
                        "❌ BAD REQUEST"
                    )

                    # لا نكرر نفس الطلب
                    break


                elif response.status_code == 401:

                    print(
                        "❌ API KEY INVALID / UNAUTHORIZED"
                    )

                    break


                elif response.status_code == 403:

                    print(
                        "❌ API ACCESS FORBIDDEN"
                    )

                    print(
                        "The project may not have "
                        "Gemini API Free Tier access."
                    )

                    break


                else:

                    if attempt < 3:

                        print(
                            "⏳ Waiting 10 seconds..."
                        )

                        time.sleep(10)


        except requests.exceptions.Timeout:

            print(
                "❌ Gemini request timed out"
            )

            if attempt < 3:

                print(
                    "⏳ Waiting 15 seconds..."
                )

                time.sleep(15)


        except Exception as e:

            print()
            print(
                "❌ Gemini request exception:"
            )

            print(
                str(e)
            )

            if attempt < 3:

                time.sleep(10)


    print()
    print("=" * 60)
    print("🚫 GEMINI ANALYSIS FAILED")
    print("=" * 60)

    return None
