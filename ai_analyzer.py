import os
import base64
import requests


# =========================================================
# SETTINGS
# =========================================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

MODEL = "gemini-2.5-flash"

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/"
    f"models/{MODEL}:generateContent"
)


# =========================================================
# ANALYSIS PROMPT
# =========================================================

ANALYSIS_PROMPT = """
أنت محلل محترف ومتقدم للأسواق المالية ومتخصص في:

ICT
SMC
Price Action
Classical Technical Analysis
Multi-Timeframe Analysis

أمامك خمس صور لنفس سوق BTCUSD، مرتبة كالتالي:

1D
4H
1H
15M
5M

مهمتك ليست تحليل كل صورة بشكل منفصل فقط.

يجب أن تربط الفريمات الخمسة مع بعضها وتخرج بتحليل واحد متكامل.

==================================================
أولوية الفريمات
==================================================

1D:
الاتجاه والهيكل العام والسيولة الرئيسية.

4H:
الهيكل الرئيسي والمناطق المؤسسية المهمة.

1H:
المناطق المهمة وتطور الهيكل المتوسط.

15M:
التأكيد والتحول في الهيكل.

5M:
التوقيت والسلوك قصير المدى.

الفريمات الكبيرة لها أولوية على الفريمات الصغيرة.

==================================================
ICT
==================================================

ابحث عندما تكون واضحة في الصور عن:

- Market Structure
- BOS
- CHoCH
- Liquidity
- Buy Side Liquidity
- Sell Side Liquidity
- Liquidity Sweep
- Stop Hunt
- Fair Value Gap
- Imbalance
- Order Block
- Breaker Block
- Mitigation
- Displacement
- Premium
- Discount
- Dealing Range

لا تفترض وجود عنصر إذا لم يكن واضحًا من الرسم.

==================================================
SMC
==================================================

حلل:

- اتجاه الهيكل
- Higher High
- Higher Low
- Lower High
- Lower Low
- BOS
- CHoCH
- Order Blocks
- FVG
- Liquidity
- Supply / Demand
- مناطق الاهتمام المؤسسية

==================================================
CLASSICAL ANALYSIS
==================================================

حلل:

- الاتجاه
- Support
- Resistance
- Breakout
- Breakdown
- Retest
- Rejection
- Consolidation
- Range
- Candlestick behavior
- Momentum
- Trend channels إذا كانت واضحة
- القمم والقيعان

==================================================
MULTI-TIMEFRAME
==================================================

اربط:

1D → 4H → 1H → 15M → 5M

مثال:

إذا كان 1D و4H هابطين ولكن 15M و5M صاعدين،
لا تعتبر ذلك تلقائيًا إشارة شراء.

حدد هل الصعود على الفريمات الصغيرة:
- اتجاه جديد
أم
- مجرد تصحيح داخل الاتجاه الأكبر.

ابحث عن هذا النوع من العلاقات.

==================================================
الأسعار
==================================================

ممنوع اختراع سعر غير واضح في الصور.

إذا كان السعر أو المستوى غير مقروء بوضوح:

اكتب:
"غير واضح من الصورة"

ولا تخمن الرقم.

==================================================
السيناريوهات
==================================================

أنشئ:

1. Bullish Scenario
2. Bearish Scenario

ثم قارن بينهما.

حدد السيناريو الذي لديه أقوى توافق.

إذا لم توجد أفضلية واضحة:

WAIT

ولا تجبر نفسك على BUY أو SELL.

==================================================
المخرجات
==================================================

اكتب التحليل باللغة العربية وبشكل احترافي.

استخدم هذا التنسيق:

━━━━━━━━━━━━━━━━━━━━
🧠 BTCUSD MULTI-TIMEFRAME
━━━━━━━━━━━━━━━━━━━━

📊 1. الاتجاه العام

1D:
4H:
1H:
15M:
5M:

━━━━━━━━━━━━━━━━━━━━
🏦 2. ICT
━━━━━━━━━━━━━━━━━━━━

Market Structure:
Liquidity:
Liquidity Sweep:
BOS:
CHoCH:
FVG:
Order Block:
Displacement:
Premium / Discount:

━━━━━━━━━━━━━━━━━━━━
🏛 3. SMC
━━━━━━━━━━━━━━━━━━━━

اذكر أقوى إشارات SMC الموجودة.

━━━━━━━━━━━━━━━━━━━━
📐 4. CLASSICAL ANALYSIS
━━━━━━━━━━━━━━━━━━━━

Trend:
Support:
Resistance:
Breakout / Breakdown:
Retest:
Candlestick behavior:

━━━━━━━━━━━━━━━━━━━━
🔗 5. MULTI-TIMEFRAME CONFLUENCE
━━━━━━━━━━━━━━━━━━━━

اشرح بالتفصيل كيف ترتبط الفريمات الخمسة.

━━━━━━━━━━━━━━━━━━━━
🟢 6. BULLISH SCENARIO
━━━━━━━━━━━━━━━━━━━━

اشرح ماذا يجب أن يحدث حتى يصبح السيناريو الصاعد قويًا.

━━━━━━━━━━━━━━━━━━━━
🔴 7. BEARISH SCENARIO
━━━━━━━━━━━━━━━━━━━━

اشرح ماذا يجب أن يحدث حتى يصبح السيناريو الهابط قويًا.

━━━━━━━━━━━━━━━━━━━━
🎯 8. BEST SCENARIO
━━━━━━━━━━━━━━━━━━━━

اختر:

BUY
SELL
WAIT

ثم اشرح السبب.

━━━━━━━━━━━━━━━━━━━━
📍 9. ENTRY LOGIC
━━━━━━━━━━━━━━━━━━━━

لا تعطِ دخولًا عشوائيًا.

اشرح شروط تأكيد الدخول.

━━━━━━━━━━━━━━━━━━━━
🛑 10. INVALIDATION
━━━━━━━━━━━━━━━━━━━━

ما الذي يلغي السيناريو المفضل؟

━━━━━━━━━━━━━━━━━━━━
🎯 11. TARGET AREAS
━━━━━━━━━━━━━━━━━━━━

حدد المناطق المستهدفة إذا كانت واضحة من الرسم.

━━━━━━━━━━━━━━━━━━━━
🔥 12. CONFLUENCE SCORE
━━━━━━━━━━━━━━━━━━━━

أعطِ درجة من 0 إلى 100.

الدرجة يجب أن تعتمد على توافق:

ICT
+
SMC
+
Classical
+
Multi-Timeframe

━━━━━━━━━━━━━━━━━━━━
⚠️ 13. RISKS
━━━━━━━━━━━━━━━━━━━━

اذكر أهم المخاطر والتعارضات الموجودة.

━━━━━━━━━━━━━━━━━━━━
🧠 14. FINAL VERDICT
━━━━━━━━━━━━━━━━━━━━

خلاصة احترافية قصيرة.

مهم:

لا تقدم ضمانًا للنتيجة المستقبلية.
لا تخترع معلومات غير موجودة في الصور.
إذا كانت البيانات غير كافية، قل بوضوح إن البيانات غير كافية.
"""


# =========================================================
# IMAGE ENCODING
# =========================================================

def image_to_base64(image_bytes):

    return base64.b64encode(
        image_bytes
    ).decode("utf-8")


# =========================================================
# GEMINI ANALYSIS
# =========================================================

def analyze_charts(images):

    if not GEMINI_API_KEY:
        print("❌ GEMINI_API_KEY is missing")
        return None

    if not images:
        print("❌ No chart images available")
        return None

    parts = []

    # التعليمات
    parts.append({
        "text": ANALYSIS_PROMPT
    })

    # الصور بالترتيب
    for timeframe, image_bytes in images:

        parts.append({
            "text": (
                f"\n\n"
                f"==============================\n"
                f"TIMEFRAME: {timeframe}\n"
                f"=============================="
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

    parts.append({
        "text": """
ابدأ التحليل الآن.

تذكر:
هذه خمس صور لنفس السوق ويجب ربطها معًا.

لا تحلل الفريمات كأنها أسواق منفصلة.
الفريمات الكبيرة تحدد السياق،
والفريمات الصغيرة تستخدم للتأكيد والتوقيت.
"""
    })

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

    # ثلاث محاولات
    for attempt in range(1, 4):

        print(
            f"🧠 Gemini analysis "
            f"attempt {attempt}/3..."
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
                        part.get("text", "")
                        for part in response_parts
                        if part.get("text")
                    )

                    if result.strip():

                        print(
                            "✅ Gemini analysis received"
                        )

                        return result

                    print(
                        "❌ Gemini response was empty"
                    )

            else:

                print(
                    "❌ Gemini API error:"
                )

                print(
                    response.text[:3000]
                )

        except Exception as e:

            print(
                f"❌ Gemini request error: {e}"
            )

        if attempt < 3:

            import time

            print(
                "⏳ Waiting before retry..."
            )

            time.sleep(8)

    print(
        "🚫 Gemini analysis failed"
    )

    return None
