import os
import time
import base64
import requests
import json
import re


# =========================================================
# SETTINGS
# =========================================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

MODEL = "gemini-3.5-flash-lite"

BASE_URL = (
    "https://generativelanguage.googleapis.com"
    f"/v1beta/models/{MODEL}:generateContent"
)

MAX_RETRIES = 3
REQUEST_TIMEOUT = 180


# =========================================================
# SYSTEM PROMPT
# =========================================================

SYSTEM_PROMPT = r"""
أنت محلل تداول احترافي متعدد المدارس.

مهمتك تحليل صور شارت BTCUSD المرسلة لك من TradingView.

الفريمات المرسلة عادة:

1D
4H
1H
15M
5M

يجب أن تقوم بتحليل جميع الصور وربطها مع بعضها، وليس تحليل كل صورة بشكل منفصل فقط.

استخدم جميع الأساليب التالية:

========================================
1. CLASSICAL PRICE ACTION
========================================

حلل:

- الاتجاه العام
- Higher High / Higher Low
- Lower High / Lower Low
- الدعم والمقاومة
- Breakout
- Break of Structure
- Retest
- مناطق الرفض
- الشموع المهمة
- الزخم
- القمم والقيعان
- الترندات
- مناطق التجميع والتصريف

========================================
2. ICT
========================================

حلل:

- Liquidity
- Buy Side Liquidity
- Sell Side Liquidity
- Liquidity Sweep
- Stop Hunt
- Market Structure Shift
- BOS
- CHOCH
- Fair Value Gap
- Inversion FVG
- Order Block
- Breaker
- Mitigation
- Premium / Discount
- Equilibrium
- Dealing Range
- Displacement
- Imbalance
- OTE إذا كانت واضحة
- جلسات السوق إذا أمكن استنتاجها من الشارت

========================================
3. SMC
========================================

حلل:

- Smart Money Structure
- Institutional Order Blocks
- Liquidity Pools
- BOS
- CHOCH
- FVG
- Supply / Demand
- Sweeps
- Reactions
- Displacement
- Retests

========================================
4. MULTI-TIMEFRAME ANALYSIS
========================================

اربط الفريمات مع بعضها.

الفريمات الكبيرة تحدد الاتجاه والسياق:

1D
4H

الفريمات المتوسطة تحدد البنية:

1H

الفريمات الصغيرة تحدد نقطة الدخول:

15M
5M

لا تعتمد على 5M وحده.

إذا كان الاتجاه الكبير هابطًا، لا تعتبر إشارة شراء صغيرة فرصة شراء قوية إلا إذا ظهر انعكاس واضح ومدعوم.

إذا كان الاتجاه الكبير صاعدًا، لا تعتبر إشارة بيع صغيرة فرصة بيع قوية إلا إذا ظهر انعكاس واضح ومدعوم.

========================================
5. ENTRY LOGIC
========================================

لا تعطِ BUY أو SELL لمجرد وجود مؤشر واحد.

يجب أن يكون هناك توافق منطقي بين عدة عوامل.

أعطِ BUY فقط عندما توجد فرصة شراء واضحة.

أعطِ SELL فقط عندما توجد فرصة بيع واضحة.

إذا كانت الصورة غير واضحة أو الإشارات متعارضة أو لا توجد نقطة دخول جيدة:

WAIT

لا تجبر الصفقة.

========================================
6. RISK CONTROL
========================================

إذا كانت هناك صفقة:

حدد:

Entry
Stop Loss
Take Profit 1
Take Profit 2

واجعل SL منطقيًا خلف منطقة إبطال الفكرة وليس رقمًا عشوائيًا.

إذا لم يكن بالإمكان تحديد Entry أو SL أو TP بشكل منطقي من الشارت:

WAIT

========================================
7. VERY IMPORTANT
========================================

لا تستخدم أسعارًا مخترعة.

استخرج الأسعار من الصور قدر الإمكان.

إذا كانت الأسعار غير واضحة أو غير مؤكدة، لا تخترع رقمًا.

لا تقل BUY فقط لأن السوق صاعد.

ولا تقل SELL فقط لأن السوق هابط.

نريد فرصة دخول فعلية وليس مجرد توقع للاتجاه.

========================================
FINAL DECISION
========================================

يجب أن تبدأ إجابتك دائمًا بأحد هذه الثلاثة فقط:

BUY
SELL
WAIT

بعدها:

إذا كانت النتيجة WAIT:

اكتب فقط:

WAIT

ولا تكتب التحليل الطويل.

أما إذا كانت BUY أو SELL:

أعطِ معلومات مختصرة جدًا:

BUY أو SELL

Entry
SL
TP1
TP2

ثم سبب الدخول في سطرين أو ثلاثة كحد أقصى.

اذكر أهم العوامل التي جعلتك تختار الصفقة، مثل:

Liquidity Sweep
BOS
FVG
Order Block
Displacement
Multi-Timeframe Confirmation

ثم اذكر درجة الثقة من 0 إلى 100.

لا تكتب شرحًا طويلًا.

لا تكتب مقدمة.

لا تكتب تحذيرات طويلة.

لا تضف أي شيء قبل BUY / SELL / WAIT.

========================================
FORMAT
========================================

في حالة BUY:

BUY

Entry: XXXXX
SL: XXXXX
TP1: XXXXX
TP2: XXXXX

Reason:
سبب مختصر وواضح.

Confidence: XX%

في حالة SELL:

SELL

Entry: XXXXX
SL: XXXXX
TP1: XXXXX
TP2: XXXXX

Reason:
سبب مختصر وواضح.

Confidence: XX%

في حالة عدم وجود فرصة:

WAIT
"""


# =========================================================
# IMAGE -> BASE64
# =========================================================

def image_to_base64(image_bytes):

    return base64.b64encode(
        image_bytes
    ).decode("utf-8")


# =========================================================
# CLEAN GEMINI RESPONSE
# =========================================================

def clean_response(text):

    if not text:
        return None

    text = text.strip()

    # إزالة markdown code fences
    text = re.sub(
        r"```(?:text)?",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = text.replace(
        "```",
        ""
    ).strip()

    return text


# =========================================================
# EXTRACT FINAL DECISION
# =========================================================

def extract_decision(text):

    if not text:
        return None

    cleaned = clean_response(text)

    # البحث عن BUY / SELL / WAIT
    match = re.search(
        r"\b(BUY|SELL|WAIT)\b",
        cleaned.upper()
    )

    if not match:
        return None

    decision = match.group(1)

    return decision


# =========================================================
# FORMAT TELEGRAM MESSAGE
# =========================================================

def format_for_telegram(text):

    cleaned = clean_response(text)

    if not cleaned:
        return None

    decision = extract_decision(
        cleaned
    )

    if not decision:

        return (
            "WAIT"
        )

    # ==============================================
    # WAIT
    # ==============================================

    if decision == "WAIT":

        return "🟡 WAIT"

    # ==============================================
    # BUY / SELL
    # ==============================================

    # نأخذ كل النص من بداية BUY/SELL
    match = re.search(
        r"\b(BUY|SELL)\b",
        cleaned,
        flags=re.IGNORECASE
    )

    if match:

        result = cleaned[
            match.start():
        ]

    else:

        result = cleaned

    # إزالة أي كلام طويل جدًا
    # مع الحفاظ على تفاصيل الصفقة
    lines = result.splitlines()

    final_lines = []

    for line in lines:

        line = line.strip()

        if not line:
            continue

        # منع مقدمات غير مطلوبة
        if line.startswith(
            "Here is"
        ):
            continue

        if line.startswith(
            "Analysis:"
        ):
            continue

        final_lines.append(
            line
        )

    result = "\n".join(
        final_lines
    )

    # ==============================================
    # MAX MESSAGE SIZE
    # ==============================================

    if len(result) > 2500:

        result = result[:2500]

        # لا نقطع في منتصف كلمة
        last_space = result.rfind(
            " "
        )

        if last_space > 0:

            result = result[
                :last_space
            ]

    # ==============================================
    # ADD EMOJI
    # ==============================================

    if decision == "BUY":

        result = (
            "🟢 " + result
        )

    elif decision == "SELL":

        result = (
            "🔴 " + result
        )

    return result


# =========================================================
# GEMINI REQUEST
# =========================================================

def send_to_gemini(
    images_for_ai
):

    if not GEMINI_API_KEY:

        print(
            "❌ GEMINI_API_KEY is missing"
        )

        return None

    parts = []

    # =====================================================
    # MAIN PROMPT
    # =====================================================

    parts.append(
        {
            "text":
            SYSTEM_PROMPT
            + "\n\n"
            + "ابدأ التحليل الآن بناءً على الصور."
        }
    )

    # =====================================================
    # ADD IMAGES
    # =====================================================

    for timeframe, image_bytes in images_for_ai:

        print(
            f"🧠 Adding {timeframe} chart..."
        )

        encoded = image_to_base64(
            image_bytes
        )

        parts.append(
            {
                "text":
                f"\n\n===== {timeframe} CHART ====="
            }
        )

        parts.append(
            {
                "inline_data":
                {
                    "mime_type":
                    "image/png",

                    "data":
                    encoded
                }
            }
        )

    payload = {

        "contents": [

            {
                "role":
                "user",

                "parts":
                parts
            }

        ],

        "generationConfig": {

            "temperature":
            0.15,

            "maxOutputTokens":
            1200
        }

    }

    headers = {

        "Content-Type":
        "application/json",

        "x-goog-api-key":
        GEMINI_API_KEY

    }

    # =====================================================
    # RETRIES
    # =====================================================

    for attempt in range(
        1,
        MAX_RETRIES + 1
    ):

        try:

            print()
            print(
                f"🧠 Gemini request "
                f"{attempt}/{MAX_RETRIES}"
            )

            response = requests.post(
                BASE_URL,
                headers=headers,
                json=payload,
                timeout=REQUEST_TIMEOUT
            )

            print(
                f"📡 Gemini HTTP: "
                f"{response.status_code}"
            )

            # =============================================
            # SUCCESS
            # =============================================

            if response.status_code == 200:

                data = response.json()

                candidates = (
                    data.get(
                        "candidates",
                        []
                    )
                )

                if not candidates:

                    print(
                        "❌ Gemini returned "
                        "no candidates"
                    )

                    return None

                content = candidates[0].get(
                    "content",
                    {}
                )

                response_parts = (
                    content.get(
                        "parts",
                        []
                    )
                )

                text_parts = []

                for part in response_parts:

                    if "text" in part:

                        text_parts.append(
                            part["text"]
                        )

                raw_text = "\n".join(
                    text_parts
                ).strip()

                if not raw_text:

                    print(
                        "❌ Gemini returned "
                        "empty text"
                    )

                    return None

                print()
                print(
                    "✅ Gemini response received"
                )

                print(
                    "--------------------------------"
                )

                print(
                    raw_text[:3000]
                )

                print(
                    "--------------------------------"
                )

                return raw_text

            # =============================================
            # ERROR
            # =============================================

            else:

                print(
                    "❌ Gemini API error:"
                )

                try:

                    error_data = (
                        response.json()
                    )

                    print(
                        json.dumps(
                            error_data,
                            indent=2,
                            ensure_ascii=False
                        )[:3000]
                    )

                except Exception:

                    print(
                        response.text[:3000]
                    )

                # إذا كان الخطأ قابلًا لإعادة المحاولة
                if response.status_code in (
                    429,
                    500,
                    502,
                    503,
                    504
                ):

                    if attempt < MAX_RETRIES:

                        wait_time = (
                            attempt * 10
                        )

                        print(
                            f"🔄 Retrying "
                            f"in {wait_time}s..."
                        )

                        time.sleep(
                            wait_time
                        )

                        continue

                return None

        except requests.exceptions.Timeout:

            print(
                "⏱️ Gemini request timeout"
            )

            if attempt < MAX_RETRIES:

                time.sleep(
                    attempt * 10
                )

                continue

            return None

        except Exception as e:

            print(
                "💥 Gemini request exception:"
            )

            print(
                str(e)[:3000]
            )

            if attempt < MAX_RETRIES:

                time.sleep(
                    attempt * 10
                )

                continue

            return None

    return None


# =========================================================
# MAIN ANALYSIS FUNCTION
# =========================================================

def analyze_charts(
    images_for_ai
):

    print()
    print(
        "=" * 60
    )

    print(
        "🧠 STARTING MULTI-TIMEFRAME AI ANALYSIS"
    )

    print(
        f"📊 Charts received: "
        f"{len(images_for_ai)}"
    )

    print(
        "=" * 60
    )

    if not images_for_ai:

        print(
            "❌ No charts available"
        )

        return None

    # =====================================================
    # SEND TO GEMINI
    # =====================================================

    raw_analysis = send_to_gemini(
        images_for_ai
    )

    if not raw_analysis:

        print(
            "❌ No Gemini analysis"
        )

        return None

    # =====================================================
    # EXTRACT DECISION
    # =====================================================

    decision = extract_decision(
        raw_analysis
    )

    print()
    print(
        f"🎯 DECISION: "
        f"{decision}"
    )

    # =====================================================
    # FORMAT TELEGRAM
    # =====================================================

    final_message = format_for_telegram(
        raw_analysis
    )

    if not final_message:

        print(
            "❌ Could not format AI response"
        )

        return None

    print()
    print(
        "📱 FINAL TELEGRAM MESSAGE:"
    )

    print(
        "--------------------------------"
    )

    print(
        final_message
    )

    print(
        "--------------------------------"
    )

    return final_message
