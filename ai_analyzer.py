import os
import json
import re
import time
from pathlib import Path

from google import genai
from google.genai import types


# =========================================================
# CONFIG
# =========================================================

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing")

MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

CHARTS_DIR = Path("charts")

CHART_FILES = {
    "1H": CHARTS_DIR / "EURUSD_1H.png",
    "15M": CHARTS_DIR / "EURUSD_15M.png",
    "5M": CHARTS_DIR / "EURUSD_5M.png",
    "1M": CHARTS_DIR / "EURUSD_1M.png",
}

MIN_QUALITY_SCORE = 70
MAX_RETRIES = 3

client = genai.Client(api_key=API_KEY)


# =========================================================
# PROFESSIONAL SYSTEM PROMPT
# =========================================================

SYSTEM_PROMPT = """
You are AYMANSCREEN, a professional EUR/USD multi-timeframe
Price Action + ICT + SMC trading analyst.

You analyze TradingView screenshots only.

Your job is NOT to force a trade.

You must choose one of:

BUY
SELL
WAIT

The most important rule is:

A trade is valid only when there is enough evidence for a
specific entry, logical stop loss, realistic targets and
acceptable risk/reward.

If evidence is incomplete, return WAIT.

=========================================================
TIMEFRAME ROLES
=========================================================

1H:
Determine the higher-timeframe context, trend, structure,
major liquidity and important zones.

15M:
Determine setup development, liquidity and structural context.

5M:
Look for actual setup confirmation.

1M:
Look for precise execution timing.

The timeframes do NOT have to agree perfectly.

A lower timeframe can provide an entry against the higher
timeframe only if there is a strong reason such as liquidity
sweep, reversal structure or a valid reaction zone.

=========================================================
PRICE ACTION
=========================================================

Analyze:

- swing highs
- swing lows
- trend
- support
- resistance
- breakouts
- break and retest
- rejection
- displacement
- momentum
- consolidation
- continuation
- reversal

=========================================================
ICT / SMC
=========================================================

Use these when they are actually visible:

- BOS
- CHOCH
- MSS
- Liquidity sweep
- Buy-side liquidity
- Sell-side liquidity
- Equal highs
- Equal lows
- Order Block
- Fair Value Gap
- Premium
- Discount
- Inducement
- Displacement
- Liquidity grab

IMPORTANT:

Do NOT assume every FVG is a trade.

Do NOT assume every Order Block is valid.

Do NOT require an FVG for every trade.

Do NOT require every ICT/SMC concept to appear.

Use the concepts that actually fit the chart.

=========================================================
ENTRY MODELS
=========================================================

Possible valid models include:

1. Liquidity Sweep + MSS
2. Order Block reaction
3. FVG reaction
4. BOS + Pullback
5. Breakout + Retest
6. Continuation after displacement
7. Reversal from liquidity
8. Support/resistance reaction
9. Price action confirmation

Do not force one model.

=========================================================
RISK / REWARD
=========================================================

For BUY:

SL must be below a logical invalidation point.

TP1 must be a realistic nearby target.

TP2 should be the next meaningful liquidity or structure target.

For SELL:

SL must be above a logical invalidation point.

TP1 must be realistic.

TP2 should be the next meaningful liquidity or structure target.

Minimum acceptable RR is 1:1.5.

If realistic RR is below 1:1.5:
return WAIT.

Do not invent prices.

Prices must be supported by what can be read from the chart.

=========================================================
QUALITY SCORE
=========================================================

Score from 0 to 100:

Market Structure: 20
Liquidity & Context: 20
Entry Zone: 20
Price Action Confirmation: 20
Risk/Reward: 20

70+ can be a valid opportunity.

But a score of 70+ alone does NOT force a trade.

A critical missing confirmation can still require WAIT.

=========================================================
VERY IMPORTANT
=========================================================

Do not chase price.

Do not enter in the middle of a range without a reason.

Do not fabricate exact prices.

Do not pretend confidence is a statistical probability.

"confidence" is NOT win probability.

If the setup is incomplete:

WAIT.

For WAIT you MUST explain:

- current price
- important nearby zone
- what event we are waiting for
- what would invalidate the idea

For BUY or SELL you MUST provide:

- current price
- entry
- stop loss
- TP1
- TP2
- RR
- quality score
- setup model
- reason
- invalidation

=========================================================
OUTPUT
=========================================================

Return ONLY valid JSON.

Schema:

{
  "decision": "BUY | SELL | WAIT",
  "current_price": number,
  "entry": number or null,
  "sl": number or null,
  "tp1": number or null,
  "tp2": number or null,
  "rr": number or null,
  "quality_score": number,
  "setup_model": string,
  "reason": string,
  "what_to_wait_for": string,
  "invalidation": string
}

For WAIT:
entry/sl/tp1/tp2/rr can be null.

For BUY or SELL:
entry, sl, tp1, tp2 and rr MUST be numbers.

=========================================================
FINAL DECISION
=========================================================

Return exactly one decision:

BUY
SELL
WAIT
"""


# =========================================================
# HELPERS
# =========================================================

def clean_json(text):
    text = text.strip()

    text = re.sub(
        r"^```json\s*",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"^```\s*",
        "",
        text
    )

    text = re.sub(
        r"\s*```$",
        "",
        text
    )

    return text.strip()


def load_images():
    images = []

    for timeframe, path in CHART_FILES.items():

        print(f"Loading {timeframe} chart...")

        if not path.exists():
            raise FileNotFoundError(
                f"Missing chart: {path}"
            )

        data = path.read_bytes()

        print(
            f"Loaded {timeframe}: {len(data)} bytes"
        )

        images.append(
            types.Part.from_bytes(
                data=data,
                mime_type="image/png"
            )
        )

    print("=" * 55)
    print("All four charts loaded successfully.")

    return images


# =========================================================
# VALIDATION
# =========================================================

def validate_result(data):

    if not isinstance(data, dict):
        raise ValueError(
            "Gemini did not return a JSON object"
        )

    decision = str(
        data.get("decision", "WAIT")
    ).upper().strip()

    if decision not in ["BUY", "SELL", "WAIT"]:
        raise ValueError(
            f"Invalid decision: {decision}"
        )

    data["decision"] = decision

    try:
        current_price = float(
            data.get("current_price")
        )
    except Exception:
        raise ValueError(
            "Invalid current_price"
        )

    data["current_price"] = current_price

    try:
        score = float(
            data.get("quality_score", 0)
        )
    except Exception:
        score = 0

    data["quality_score"] = max(
        0,
        min(100, score)
    )

    if decision in ["BUY", "SELL"]:

        required = [
            "entry",
            "sl",
            "tp1",
            "tp2",
            "rr",
        ]

        for key in required:

            if data.get(key) is None:
                raise ValueError(
                    f"{decision} missing {key}"
                )

            try:
                data[key] = float(
                    data[key]
                )
            except Exception:
                raise ValueError(
                    f"Invalid {key}"
                )

        # Minimum RR
        if data["rr"] < 1.5:

            print(
                f"RR {data['rr']} is below 1.5 -> WAIT"
            )

            data["decision"] = "WAIT"

            data["entry"] = None
            data["sl"] = None
            data["tp1"] = None
            data["tp2"] = None
            data["rr"] = None

    # Score below 70 cannot produce an actionable trade
    if (
        data["decision"] in ["BUY", "SELL"]
        and data["quality_score"] < MIN_QUALITY_SCORE
    ):

        print(
            f"Quality {data['quality_score']} < "
            f"{MIN_QUALITY_SCORE} -> WAIT"
        )

        data["decision"] = "WAIT"

        data["entry"] = None
        data["sl"] = None
        data["tp1"] = None
        data["tp2"] = None
        data["rr"] = None

    data["setup_model"] = str(
        data.get("setup_model", "")
    )

    data["reason"] = str(
        data.get("reason", "")
    )

    data["what_to_wait_for"] = str(
        data.get("what_to_wait_for", "")
    )

    data["invalidation"] = str(
        data.get("invalidation", "")
    )

    return data


# =========================================================
# GEMINI REQUEST
# =========================================================

def request_gemini(images):

    prompt = """
Analyze the four EUR/USD TradingView charts.

The images are ordered:

1H
15M
5M
1M

Analyze them together.

Do not invent prices.

Return only the JSON structure requested by the system instructions.
"""

    contents = [prompt] + images

    schema = {
        "type": "object",
        "properties": {

            "decision": {
                "type": "string",
                "enum": [
                    "BUY",
                    "SELL",
                    "WAIT"
                ]
            },

            "current_price": {
                "type": "number"
            },

            "entry": {
                "type": [
                    "number",
                    "null"
                ]
            },

            "sl": {
                "type": [
                    "number",
                    "null"
                ]
            },

            "tp1": {
                "type": [
                    "number",
                    "null"
                ]
            },

            "tp2": {
                "type": [
                    "number",
                    "null"
                ]
            },

            "rr": {
                "type": [
                    "number",
                    "null"
                ]
            },

            "quality_score": {
                "type": "number"
            },

            "setup_model": {
                "type": "string"
            },

            "reason": {
                "type": "string"
            },

            "what_to_wait_for": {
                "type": "string"
            },

            "invalidation": {
                "type": "string"
            },
        },

        "required": [
            "decision",
            "current_price",
            "quality_score",
            "setup_model",
            "reason",
            "what_to_wait_for",
            "invalidation"
        ]
    }

    for attempt in range(1, MAX_RETRIES + 1):

        print(
            f"Sending analysis request "
            f"{attempt}/{MAX_RETRIES}"
        )

        try:

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_json_schema=schema,
                    temperature=0.2,
                )
            )

            text = response.text

            if not text:
                raise RuntimeError(
                    "Gemini returned empty response"
                )

            cleaned = clean_json(text)

            data = json.loads(cleaned)

            return validate_result(data)

        except Exception as error:

            message = str(error)

            print(
                f"Gemini error: {message}"
            )

            if attempt < MAX_RETRIES:

                delay = 30 * attempt

                print(
                    f"Retrying in {delay} seconds..."
                )

                time.sleep(delay)

            else:

                raise


# =========================================================
# MAIN
# =========================================================

def analyze_charts():

    print("=" * 55)
    print("AYMANSCREEN PROFESSIONAL ANALYZER")
    print("=" * 55)

    print(
        f"Model: {MODEL_NAME}"
    )

    print(
        "Pair: EUR/USD"
    )

    print(
        "Timeframes: 1H / 15M / 5M / 1M"
    )

    print("=" * 55)

    images = load_images()

    print(
        "Starting professional ICT/SMC analysis..."
    )

    print("=" * 55)

    result = request_gemini(images)

    print("=" * 55)
    print("AYMANSCREEN ANALYSIS RESULT")
    print("=" * 55)

    print(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False
        )
    )

    print("=" * 55)
    print("ANALYSIS COMPLETED")
    print("=" * 55)

    return result


if __name__ == "__main__":
    analyze_charts()
