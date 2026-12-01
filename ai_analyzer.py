import os
import sys
import time
from pathlib import Path

from google import genai
from google.genai import types


# ==========================================
# AYMANSCREEN CONFIGURATION
# ==========================================

MODEL_NAME = "gemini-4-hydrogen"

CHARTS_DIR = Path("charts")

CHART_FILES = {
    "1H": "EURUSD_1H.png",
    "15M": "EURUSD_15M.png",
    "5M": "EURUSD_5M.png",
    "1M": "EURUSD_1M.png",
}

MIN_CONFIDENCE = 70


# ==========================================
# SYSTEM INSTRUCTIONS
# ==========================================

SYSTEM_PROMPT = """
You are AYMANSCREEN, a professional EUR/USD
multi-timeframe trading analyst.

Your analysis must combine:

1. ICT concepts.
2. Smart Money Concepts (SMC).
3. Classic Price Action.
4. Support and Resistance.
5. Market Structure.
6. Liquidity Analysis.
7. Candlestick Analysis.
8. Multi-Timeframe Confirmation.

IMPORTANT DEFINITIONS:

ORDER BLOCK:
A price zone associated with the last opposing
candle before a strong impulsive move that
breaks market structure.

FAIR VALUE GAP (FVG):
A three-candle imbalance where price moves
inefficiently and leaves an unfilled gap.

BOS:
Break of Structure. Price breaks an important
previous swing high or swing low in the
direction of the current trend.

CHOCH:
Change of Character. An early structural
signal suggesting a possible trend change.

LIQUIDITY:
Areas where stop-loss orders are likely
clustered, commonly above swing highs or
below swing lows.

LIQUIDITY SWEEP:
Price temporarily takes liquidity beyond
a high or low and then reverses.

DISPLACEMENT:
A strong impulsive price movement showing
clear directional strength.

PREMIUM:
The upper half of a selected dealing range.

DISCOUNT:
The lower half of a selected dealing range.

Do not confuse these concepts.

GENERAL RULES:

- Analyze only EUR/USD.
- Use all four provided chart images.
- Never invent prices or indicators.
- If a price is unreadable, say so.
- Do not assume a pattern exists without
  visual evidence.
- Do not force a trade.
- WAIT is a valid result.
- Preserve capital.
- Never claim a trade is guaranteed.
"""


# ==========================================
# ANALYSIS INSTRUCTIONS
# ==========================================

ANALYSIS_PROMPT = """
Analyze the four EUR/USD chart images.

TIMEFRAMES:

1H = Main market direction.
15M = Intraday structure and setup.
5M = Entry confirmation.
1M = Precise entry timing.

Follow this exact process:

STEP 1 - HIGHER TIMEFRAME

Analyze the 1H chart:

- Overall trend.
- Market structure.
- BOS and CHOCH.
- Important support and resistance.
- Liquidity zones.
- Order blocks.
- Fair Value Gaps.

STEP 2 - SETUP

Analyze the 15M chart:

- Is the market trending or ranging?
- Is liquidity being targeted?
- Is there a valid setup?
- Is the setup consistent with 1H?

STEP 3 - CONFIRMATION

Analyze the 5M chart:

- Entry confirmation.
- Price action.
- Displacement.
- FVG or Order Block reaction.
- Possible invalidation level.

STEP 4 - ENTRY

Analyze the 1M chart:

- Is there a clear entry trigger?
- Is the entry too late?
- Is price too far from the planned entry?

STEP 5 - FINAL DECISION

Choose only one:

BUY
SELL
WAIT

A trade is acceptable only if:

- The direction is reasonably supported.
- Multiple timeframes agree.
- There is a clear entry area.
- Stop Loss has a logical location.
- Risk-to-Reward is at least 1:1.5.
- Estimated confidence is at least 70%.

If these conditions are not met, choose WAIT.

Do not invent an entry to satisfy the requirements.

OUTPUT FORMAT:

PAIR: EUR/USD

1. MARKET DIRECTION:
Bullish / Bearish / Neutral

2. 1H ANALYSIS:
Explain the main structure.

3. 15M ANALYSIS:
Explain the setup.

4. 5M ANALYSIS:
Explain confirmation.

5. 1M ANALYSIS:
Explain entry timing.

6. ICT / SMC:
Explain relevant concepts actually visible.

7. FINAL DECISION:
BUY / SELL / WAIT

8. TRADE PLAN:

Entry:
Stop Loss:
Take Profit 1:
Take Profit 2:
Risk to Reward:

9. CONFIDENCE:
Percentage from 0 to 100.

10. REASONS:
List the strongest reasons supporting
the decision.

11. INVALIDATION:
Explain what would cancel the setup.

12. FINAL NOTE:
Explain whether the opportunity is ready
or whether waiting is better.

IMPORTANT:
If confidence is below 70%, the final
decision MUST be WAIT.
"""
# ==========================================
# IMAGE LOADING
# ==========================================

def load_chart(timeframe, filename):

    image_path = CHARTS_DIR / filename

    if not image_path.exists():
        raise FileNotFoundError(
            f"Missing chart: {image_path}"
        )

    image_bytes = image_path.read_bytes()

    print(
        f"Loaded {timeframe}: "
        f"{len(image_bytes)} bytes"
    )

    return types.Part.from_bytes(
        data=image_bytes,
        mime_type="image/png"
    )


# ==========================================
# GEMINI ANALYSIS
# ==========================================

def analyze_charts():

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing!"
        )

    print("=" * 50)
    print("AYMANSCREEN AI ANALYZER STARTED")
    print("=" * 50)

    print(f"Model: {MODEL_NAME}")

    client = genai.Client(
        api_key=api_key
    )

    chart_parts = []

    for timeframe, filename in CHART_FILES.items():

        print(f"Loading {timeframe} chart...")

        chart = load_chart(
            timeframe,
            filename
        )

        chart_parts.append(
            types.Part.from_text(
                text=f"EUR/USD {timeframe} chart:"
            )
        )

        chart_parts.append(chart)

    contents = [
        types.Part.from_text(
            text=SYSTEM_PROMPT
        ),
        *chart_parts,
        types.Part.from_text(
            text=ANALYSIS_PROMPT
        )
    ]

    print("=" * 50)
    print("Sending four charts to Gemini...")
    print("=" * 50)

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=contents,
        config=types.GenerateContentConfig(
            temperature=0.2,
            max_output_tokens=3000
        )
    )

    result = response.text

    if not result:
        raise RuntimeError(
            "Gemini returned an empty response."
        )

    print("=" * 50)
    print("GEMINI ANALYSIS COMPLETED")
    print("=" * 50)

    print(result)

    return result


# ==========================================
# MAIN
# ==========================================

def main():

    try:

        analyze_charts()

        print("=" * 50)
        print("AYMANSCREEN FINISHED SUCCESSFULLY")
        print("=" * 50)

    except Exception as error:

        print("=" * 50)
        print("AYMANSCREEN ERROR")
        print("=" * 50)

        print(type(error).__name__)
        print(str(error))

        raise


if __name__ == "__main__":
    main()
