import os
import json
import re
from google import genai


API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise RuntimeError("❌ GEMINI_API_KEY is missing")

client = genai.Client(api_key=API_KEY)


MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


SYSTEM_PROMPT = """
You are an expert BTCUSD scalping trading analyst.

Your job is to analyze multiple TradingView chart screenshots.

Use ALL of these approaches together:

1. Price Action
2. ICT
3. Smart Money Concepts (SMC)
4. Market Structure
5. Liquidity
6. Break of Structure (BOS)
7. Change of Character (CHOCH)
8. Liquidity Sweeps
9. Displacement
10. Fair Value Gaps (FVG)
11. Order Blocks (OB)
12. Support and Resistance
13. Multi-timeframe confirmation

TIMEFRAME ROLES:

1H:
Determine the main directional bias.

15M:
Analyze structure and liquidity.

5M:
Find the actual ICT/SMC setup.

1M:
Find the precise scalping entry.

SCALPING MODEL:

Look for this sequence when possible:

Liquidity Sweep
→ MSS / CHOCH
→ Displacement
→ FVG / Order Block
→ Retest
→ Entry

Do NOT enter simply because price is moving.

Avoid chasing candles.

Avoid weak setups.

If the setup is unclear, return WAIT.

If higher and lower timeframes strongly conflict, prefer WAIT.

Risk management is extremely important.

The bot must NEVER invent a price that is not supported by the chart.

IMPORTANT:

Return ONLY valid JSON.

Do not use markdown.

Do not write explanations outside JSON.

For BUY:

{
  "decision": "BUY",
  "entry": number,
  "sl": number,
  "tp1": number,
  "tp2": number,
  "confidence": number,
  "reason": "short explanation"
}

For SELL:

{
  "decision": "SELL",
  "entry": number,
  "sl": number,
  "tp1": number,
  "tp2": number,
  "confidence": number,
  "reason": "short explanation"
}

For WAIT:

{
  "decision": "WAIT",
  "entry": null,
  "sl": null,
  "tp1": null,
  "tp2": null,
  "confidence": number,
  "reason": "short explanation"
}

CONFIDENCE:

0-59 = weak
60-69 = moderate
70-79 = good
80-89 = strong
90-100 = very strong

Only give BUY or SELL when confidence is at least 70.

For a scalping setup, TP1 should be the first realistic target.

TP2 should be the next liquidity/structure target.

SL must invalidate the setup.

Never place SL randomly.

Never place TP randomly.

Current symbol is BTCUSD.
"""


def clean_json(text):

    text = text.strip()

    # Remove markdown fences if Gemini adds them
    text = re.sub(r"^```json", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^```", "", text)
    text = re.sub(r"```$", "", text)

    return text.strip()


def validate_signal(data):

    if not isinstance(data, dict):
        raise ValueError("Gemini response is not a JSON object")

    decision = str(
        data.get("decision", "WAIT")
    ).upper()

    if decision not in ["BUY", "SELL", "WAIT"]:
        raise ValueError(f"Invalid decision: {decision}")

    confidence = float(
        data.get("confidence", 0)
    )

    if confidence < 0 or confidence > 100:
        raise ValueError("Invalid confidence")

    if decision in ["BUY", "SELL"]:

        required = [
            "entry",
            "sl",
            "tp1",
            "tp2"
        ]

        for key in required:

            if data.get(key) is None:
                raise ValueError(
                    f"Missing {key}"
                )

            float(data[key])

        if confidence < 70:
            print(
                f"⚠️ Confidence {confidence} < 70"
            )

            data["decision"] = "WAIT"

            data["entry"] = None
            data["sl"] = None
            data["tp1"] = None
            data["tp2"] = None

    else:

        data["entry"] = None
        data["sl"] = None
        data["tp1"] = None
        data["tp2"] = None

    data["decision"] = decision
    data["confidence"] = confidence
    data["reason"] = str(
        data.get("reason", "")
    )

    return data


def analyze_images(image_paths):

    print("\n================================")
    print("🤖 GEMINI BTCUSD SCALPING ANALYSIS")
    print("================================")

    uploaded_images = []

    for path in image_paths:

        if not os.path.exists(path):
            print(f"⚠️ Image not found: {path}")
            continue

        print(f"📤 Uploading: {path}")

        try:

            uploaded = client.files.upload(
                file=path
            )

            uploaded_images.append(
                uploaded
            )

        except Exception as e:

            print(
                f"❌ Upload failed: {path}"
            )

            print(e)

    if not uploaded_images:
        raise RuntimeError(
            "❌ No chart images available"
        )

    prompt = SYSTEM_PROMPT + """

Analyze the attached BTCUSD charts.

The images correspond to these timeframes:

1H
15M
5M
1M

Determine whether there is a valid scalping setup RIGHT NOW.

Return ONLY the JSON signal.
"""

    try:

        response = client.models.generate_content(
            model=MODEL,
            contents=[
                prompt,
                *uploaded_images
            ]
        )

    except Exception as e:

        print("❌ Gemini request failed")
        print(e)

        return {
            "decision": "WAIT",
            "entry": None,
            "sl": None,
            "tp1": None,
            "tp2": None,
            "confidence": 0,
            "reason": "Gemini request failed"
        }

    raw = response.text

    print("\n========== GEMINI RAW ==========")
    print(raw)
    print("================================")

    try:

        cleaned = clean_json(raw)

        data = json.loads(cleaned)

        data = validate_signal(data)

    except Exception as e:

        print("\n❌ Invalid Gemini JSON")
        print(e)

        return {
            "decision": "WAIT",
            "entry": None,
            "sl": None,
            "tp1": None,
            "tp2": None,
            "confidence": 0,
            "reason": "Invalid Gemini response"
        }

    print("\n========== SIGNAL ==========")
    print(json.dumps(
        data,
        indent=2,
        ensure_ascii=False
    ))
    print("============================")

    return data


def signal_to_telegram(signal):

    decision = signal["decision"]

    if decision == "WAIT":

        return "🟡 WAIT"

    if decision == "BUY":

        return f"""🟢 BUY

Entry: {signal['entry']}
SL: {signal['sl']}
TP1: {signal['tp1']}
TP2: {signal['tp2']}

Reason: {signal['reason']}

Confidence: {signal['confidence']}%"""

    if decision == "SELL":

        return f"""🔴 SELL

Entry: {signal['entry']}
SL: {signal['sl']}
TP1: {signal['tp1']}
TP2: {signal['tp2']}

Reason: {signal['reason']}

Confidence: {signal['confidence']}%"""

    return "🟡 WAIT"


if __name__ == "__main__":

    import sys

    if len(sys.argv) < 2:

        print(
            "Usage:"
        )

        print(
            "python ai_analyzer.py image1.png image2.png ..."
        )

        raise SystemExit(1)

    images = sys.argv[1:]

    signal = analyze_images(images)

    print("\n📱 TELEGRAM MESSAGE:\n")

    print(
        signal_to_telegram(signal)
    )
