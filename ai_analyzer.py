import os
import sys
from pathlib import Path

from google import genai
from google.genai import types


# ==========================================
# SETTINGS
# ==========================================

MODEL_NAME = "gemini-3.8-flash"

CHARTS_DIR = Path("charts")

TIMEFRAMES = {
    "1H": "EURUSD_1H.png",
    "15M": "EURUSD_15M.png",
    "5M": "EURUSD_5M.png",
    "1M": "EURUSD_1M.png"
}

MIN_CONFIDENCE = 70

MAX_OUTPUT_TOKENS = 2500


# ==========================================
# LOG
# ==========================================

def log(message):

    print(
        f"[AI ANALYZER] {message}",
        flush=True
    )


# ==========================================
# CHECK API KEY
# ==========================================

def create_client():

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:

        raise RuntimeError(
            "GEMINI_API_KEY secret is missing"
        )

    return genai.Client(
        api_key=api_key
    )


# ==========================================
# CHECK CHART IMAGES
# ==========================================

def get_chart_images():

    images = {}

    for timeframe, filename in TIMEFRAMES.items():

        image_path = CHARTS_DIR / filename

        if not image_path.exists():

            raise FileNotFoundError(
                f"Missing chart: {filename}"
            )

        if image_path.stat().st_size < 10000:

            raise RuntimeError(
                f"Chart image is too small: {filename}"
            )

        images[timeframe] = image_path

        log(
            f"Loaded {timeframe}: "
            f"{image_path.stat().st_size} bytes"
        )

    return images


# ==========================================
# READ IMAGE
# ==========================================

def load_image(image_path):

    with open(image_path, "rb") as file:

        image_bytes = file.read()

    return types.Part.from_bytes(
        data=image_bytes,
        mime_type="image/png"
    )


# ==========================================
# ANALYSIS PROMPT
# ==========================================

SYSTEM_PROMPT = """
You are an advanced professional EUR/USD
multi-timeframe scalping analyst.

Your task is to analyze four TradingView charts
together and identify high-quality trading setups.

You must combine:

1. ICT concepts.
2. Smart Money Concepts (SMC).
3. Classical Price Action.
4. Classical Technical Analysis.
5. Market Structure.
6. Liquidity Analysis.
7. Multi-Timeframe Confluence.

IMPORTANT:

The provided charts are ordered as:

1H = Higher timeframe direction.
15M = Market structure and liquidity.
5M = Setup identification.
1M = Entry timing and confirmation.

Do not analyze each chart independently.
Connect all timeframes into one coherent analysis.

Do not invent prices, levels, candles or indicators.
If a price cannot be read clearly, say so.

Do not assume that every ICT or SMC concept
must appear in every trade.

Use concepts only when supported by the charts.
"""
# ==========================================
# FULL ANALYSIS INSTRUCTIONS
# ==========================================

ANALYSIS_PROMPT = """

Analyze the four EUR/USD charts.

Follow this exact structure:

SECTION 1 - MARKET DIRECTION

- Overall direction.
- 1H trend.
- 15M structure.
- Is the market bullish, bearish or ranging?

SECTION 2 - ICT AND SMC

Check for:

- BOS.
- CHOCH.
- Order Blocks.
- Fair Value Gaps.
- Liquidity Pools.
- Buy Side Liquidity.
- Sell Side Liquidity.
- Liquidity Sweeps.
- Premium and Discount.
- Displacement.

Explain which concepts are actually visible.

SECTION 3 - PRICE ACTION

Analyze:

- Candlestick behavior.
- Rejection candles.
- Engulfing patterns.
- Support and resistance.
- Breakouts and retests.
- Momentum.

SECTION 4 - MULTI-TIMEFRAME AGREEMENT

Explain whether 1H, 15M, 5M and 1M
agree with each other.

Identify any conflicts.

SECTION 5 - SCALPING OPPORTUNITY

Search for a possible trade.

A trade should preferably have:

- A clear market direction.
- A logical liquidity target.
- A meaningful structure confirmation.
- A reasonable entry location.
- A logical stop loss.
- A favorable risk/reward ratio.

Do not require every ICT or SMC condition.

SECTION 6 - FINAL DECISION

Return exactly one decision:

BUY
SELL
WAIT

Confidence: XX%

If confidence is below 70%, decision MUST be WAIT.

If the charts are unclear or insufficient,
decision MUST be WAIT.

For BUY or SELL provide:

Entry:
Stop Loss:
Take Profit 1:
Take Profit 2:
Risk/Reward:
Confidence:

Explain the reasons briefly.

If WAIT, explain what confirmation is missing.

IMPORTANT RULES:

- Never invent exact market prices.
- Do not provide fake precision.
- Do not force a trade.
- Never claim certainty.
- A confidence score is an analytical estimate,
  not a statistical probability of winning.
- Do not execute trades.
- Preserve capital as the highest priority.

Write the final analysis in clear Arabic.
"""


# ==========================================
# ANALYZE CHARTS
# ==========================================

def analyze_charts():

    log("Starting Gemini analysis...")

    client = create_client()

    images = get_chart_images()

    contents = [

        SYSTEM_PROMPT,

        ANALYSIS_PROMPT,

        "CHART 1: EUR/USD 1H",
        load_image(images["1H"]),

        "CHART 2: EUR/USD 15M",
        load_image(images["15M"]),

        "CHART 3: EUR/USD 5M",
        load_image(images["5M"]),

        "CHART 4: EUR/USD 1M",
        load_image(images["1M"])

    ]

    log("Sending four charts to Gemini...")

    response = client.models.generate_content(

        model=MODEL_NAME,

        contents=contents,

        config=types.GenerateContentConfig(

            temperature=0.2,

            max_output_tokens=MAX_OUTPUT_TOKENS

        )

    )

    result = response.text

    if not result:

        raise RuntimeError(
            "Gemini returned an empty response"
        )

    log("Gemini analysis completed.")

    return result


# ==========================================
# MAIN
# ==========================================

def main():

    log("AYMANSCREEN AI ANALYZER STARTED")

    analysis = analyze_charts()

    print("\n")
    print("=" * 50)
    print("GEMINI EURUSD ANALYSIS")
    print("=" * 50)

    print(analysis)

    print("=" * 50)

    return analysis


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:

        main()

    except Exception as error:

        log(f"ERROR: {error}")

        sys.exit(1)
