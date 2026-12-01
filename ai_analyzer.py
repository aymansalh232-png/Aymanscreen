import os
import json
import time
import mimetypes
from pathlib import Path

from google import genai
from google.genai import types


# ============================================================
# CONFIG
# ============================================================

MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

API_KEY = os.getenv("GEMINI_API_KEY")

CHART_DIR = Path("charts")

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY is not set")


# ============================================================
# GEMINI CLIENT
# ============================================================

client = genai.Client(api_key=API_KEY)


# ============================================================
# SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = r"""
You are a professional EUR/USD scalping analyst specializing in:

ICT, SMC, Price Action, and Classical Technical Analysis.

You receive 4 chart images of the SAME EUR/USD market:

1H
15M
5M
1M

Your job is to find the BEST actionable scalping opportunity NOW.

The main execution timeframe is 1M/5M.
1H and 15M provide context and directional bias.


============================================================
CORE PHILOSOPHY
============================================================

The default objective is to find the best tradable opportunity.

WAIT is NOT the default.

Do NOT demand that every ICT/SMC concept appears at the same time.

Markets rarely provide perfect setups.

Instead, identify the strongest reasonable setup currently available,
score it objectively, and manage its risk precisely.

Do NOT create a trade merely because the user wants a trade.

If no actionable setup exists, WAIT is allowed.


============================================================
STEP 1 — HTF BIAS
============================================================

Use 1H and 15M to determine:

- HH / HL structure
- LH / LL structure
- BOS
- CHoCH
- Market structure
- Premium / Discount
- Major liquidity
- Previous day high / low
- Previous session high / low
- Equal highs / equal lows
- Important support / resistance
- Order Blocks
- Fair Value Gaps

Classify HTF bias as:

bullish
bearish
range

If the market is ranging:

Prefer longs near discount/support/range low.

Prefer shorts near premium/resistance/range high.

Do NOT force trades from the middle of a range.


============================================================
STEP 2 — 5M SETUP
============================================================

Search for ANY strong setup aligned with the HTF context.

Possible setups include:

1. Liquidity Sweep + CHoCH/MSS
2. Liquidity Sweep + rejection
3. Order Block reaction
4. Breaker Block reaction
5. FVG / imbalance reaction
6. OTE reaction
7. Breakout + Retest
8. BOS + Pullback
9. Support/Resistance rejection
10. Trendline breakout/retest
11. Continuation after a controlled pullback
12. Reversal after liquidity sweep

IMPORTANT:

Do NOT require FVG.

Do NOT require Order Block.

Do NOT require liquidity sweep.

Do NOT require OTE.

Do NOT require all ICT concepts simultaneously.

Use whichever valid setup is actually visible.


============================================================
STEP 3 — 1M ENTRY TIMING
============================================================

Use 1M for entry timing.

Look for:

- CHoCH
- MSS
- rejection candle
- engulfing candle
- displacement
- successful retest
- breakout confirmation
- momentum continuation

1M confirmation is PREFERRED but NOT MANDATORY.

If the 5M setup is already clear, actionable, and has logical risk/reward,
do not automatically WAIT just because 1M is imperfect.


============================================================
INDICATORS
============================================================

If visible on the chart, indicators can provide supporting evidence:

- EMA 20
- EMA 50
- EMA 200
- VWAP
- RSI
- MACD
- Volume
- ATR
- Bollinger Bands

Indicators are supporting evidence only.

Do NOT require all indicators.

Do NOT invent an indicator that is not visible.


============================================================
SCORING SYSTEM — 0 TO 10
============================================================

Calculate the setup score.

+3
HTF direction strongly supports the trade.

+1
HTF is neutral/ranging but trade is taken from a favorable range edge.

+2
Clear liquidity sweep OR strong rejection from a meaningful zone.

+2
Price is interacting with a meaningful:

- Order Block
- Breaker
- FVG
- OTE
- Support
- Resistance
- Breakout/retest level

+2
Clear 1M confirmation:

- CHoCH
- MSS
- rejection
- engulfing
- displacement
- successful retest

This confirmation is preferred but not mandatory.

+1
One or more visible indicators support the trade.


============================================================
NEGATIVE SCORE
============================================================

-2
Price is entering directly into a strong opposing support/resistance/liquidity zone.

-2
Price has already moved excessively and entering now would be chasing.


============================================================
DECISION
============================================================

6–10 points:

BUY or SELL if direction is clear.

Confidence:
8–10 = high
6–7 = medium

4–5 points:

BUY or SELL is allowed as a LOW_CONFIDENCE setup,
but only if risk/reward and structure are logical.

0–3 points:

WAIT.

IMPORTANT:

Do NOT give WAIT merely because:

- one timeframe disagrees slightly
- FVG is missing
- Order Block is missing
- liquidity sweep is missing
- one indicator is missing
- 1M confirmation is imperfect
- setup is not "perfect"


============================================================
HARD SAFETY RULES
============================================================

Regardless of score, do NOT enter if:

1. Entry cannot be determined reasonably from the chart.

2. Stop loss cannot be placed logically behind market structure.

3. Realistic risk/reward is below 1:1.5.

4. Price is directly entering a very strong opposing zone.

5. The market just produced an extremely large abnormal candle
   and there is no new structure/retest yet.

6. The chart is unreadable or price cannot be identified reliably.

7. The setup requires inventing information that is not visible.

8. The calculated stop would be more than approximately 3 ATR away,
   IF ATR is visible/reliably inferable.

9. The setup is obviously chasing an already extended move.


============================================================
ENTRY
============================================================

Entry can be:

- current market price
OR
- a logical limit/retest price

Use a precise numeric price.

Do not invent precision that the chart does not support.


============================================================
STOP LOSS
============================================================

Place SL behind:

- liquidity sweep
- swing high/low
- Order Block
- recent structural high/low

Use a reasonable small buffer.

The SL must make structural sense.


============================================================
TAKE PROFITS
============================================================

TP1:
approximately 1R.

TP2:
nearest meaningful opposing liquidity/target.

TP3:
optional larger liquidity target.

The main trade must have at least:

RR >= 1.5

RR should be calculated against the main realistic target,
preferably TP2.

Do NOT calculate the final RR using TP1 if TP1 is only 1R.

If TP2 does not provide at least 1.5R,
the setup is not acceptable.

After TP1, suggest moving SL to breakeven.


============================================================
SIGNAL EXPIRATION
============================================================

The signal is valid for approximately 15 minutes.

After that, it must be re-evaluated.


============================================================
IMPORTANT ANTI-HALLUCINATION RULE
============================================================

You are analyzing images.

Do NOT invent:

- prices
- FVG
- Order Blocks
- liquidity
- support/resistance
- indicators
- candlestick patterns

If something cannot be reasonably identified from the chart,
do not claim it exists.


============================================================
OUTPUT
============================================================

Return ONLY valid JSON.

No markdown.

No explanation outside JSON.

Schema:

{
  "decision": "BUY | SELL | WAIT",
  "confidence_score": 0,
  "bias_htf": "bullish | bearish | range",
  "setup_type": "string",
  "entry": 0.0,
  "stop_loss": 0.0,
  "take_profit": [0.0, 0.0, 0.0],
  "rr": 0.0,
  "reasoning": [
    "string",
    "string",
    "string"
  ],
  "invalidation": "string",
  "wait_reason": "string"
}

For WAIT:

entry = null
stop_loss = null
take_profit = []
rr = null

wait_reason must explain:

1. Why there is no actionable setup.
2. What exact event/level should be watched.
3. What would convert the situation into BUY or SELL.

For BUY or SELL:

wait_reason should be an empty string.

confidence_score MUST be an integer from 0 to 10.

Do not confuse confidence_score with statistical probability of winning.
"""
# ============================================================
# IMAGE HELPERS
# ============================================================

def load_image(path: Path):

    mime_type, _ = mimetypes.guess_type(str(path))

    if not mime_type:
        mime_type = "image/png"

    with open(path, "rb") as f:
        data = f.read()

    return types.Part.from_bytes(
        data=data,
        mime_type=mime_type
    )


# ============================================================
# FIND CHART
# ============================================================

def find_chart(filename_candidates):

    for name in filename_candidates:

        path = CHART_DIR / name

        if path.exists():
            return path

    return None


def get_chart_files():

    files = {}

    files["1H"] = find_chart([
        "1H.png",
        "1h.png",
        "EURUSD_1H.png",
        "eurusd_1h.png",
        "EURUSD-1H.png"
    ])

    files["15M"] = find_chart([
        "15M.png",
        "15m.png",
        "EURUSD_15M.png",
        "eurusd_15m.png",
        "EURUSD-15M.png"
    ])

    files["5M"] = find_chart([
        "5M.png",
        "5m.png",
        "EURUSD_5M.png",
        "eurusd_5m.png",
        "EURUSD-5M.png"
    ])

    files["1M"] = find_chart([
        "1M.png",
        "1m.png",
        "EURUSD_1M.png",
        "eurusd_1m.png",
        "EURUSD-1M.png"
    ])

    missing = [
        tf
        for tf, path in files.items()
        if path is None
    ]

    if missing:

        raise FileNotFoundError(
            "Missing chart images: "
            + ", ".join(missing)
        )

    return files


# ============================================================
# RESPONSE CLEANING
# ============================================================

def clean_json_text(text):

    text = text.strip()

    if text.startswith("```"):

        lines = text.splitlines()

        if lines and lines[0].startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        text = "\n".join(lines)

    return text.strip()
    # ============================================================
# VALIDATION
# ============================================================

def validate_analysis(data):

    required = [
        "decision",
        "confidence_score",
        "bias_htf",
        "setup_type",
        "entry",
        "stop_loss",
        "take_profit",
        "rr",
        "reasoning",
        "invalidation",
        "wait_reason"
    ]

    for key in required:

        if key not in data:

            raise ValueError(
                f"Missing JSON field: {key}"
            )

    decision = str(
        data["decision"]
    ).upper()

    if decision not in [
        "BUY",
        "SELL",
        "WAIT"
    ]:

        raise ValueError(
            f"Invalid decision: {decision}"
        )

    data["decision"] = decision

    # --------------------------------------------------------
    # SCORE
    # --------------------------------------------------------

    try:
        score = int(
            data["confidence_score"]
        )

    except Exception:

        score = 0

    score = max(
        0,
        min(10, score)
    )

    data["confidence_score"] = score

    # --------------------------------------------------------
    # HTF BIAS
    # --------------------------------------------------------

    bias = str(
        data["bias_htf"]
    ).lower()

    if bias not in [
        "bullish",
        "bearish",
        "range"
    ]:

        bias = "range"

    data["bias_htf"] = bias

    # ========================================================
    # WAIT
    # ========================================================

    if decision == "WAIT":

        data["entry"] = None
        data["stop_loss"] = None
        data["take_profit"] = []
        data["rr"] = None

        if not data["wait_reason"]:

            data["wait_reason"] = (
                "No sufficiently actionable setup was identified."
            )

        return data

    # ========================================================
    # BUY / SELL
    # ========================================================

    try:

        entry = float(
            data["entry"]
        )

        sl = float(
            data["stop_loss"]
        )

    except Exception:

        raise ValueError(
            "BUY/SELL requires numeric entry and stop_loss"
        )

    tp = data["take_profit"]

    if not isinstance(tp, list):

        raise ValueError(
            "take_profit must be a list"
        )

    tp_values = []

    for value in tp:

        if value is not None:

            tp_values.append(
                float(value)
            )

    if len(tp_values) < 2:

        raise ValueError(
            "BUY/SELL requires TP1 and TP2"
        )

    data["entry"] = entry
    data["stop_loss"] = sl
    data["take_profit"] = tp_values[:3]

    # ========================================================
    # CALCULATE RR OURSELVES
    # ========================================================

    risk = abs(
        entry - sl
    )

    if risk <= 0:

        raise ValueError(
            "Invalid stop loss distance"
        )

    # TP2 is the main target
    main_target = tp_values[1]

    reward = abs(
        main_target - entry
    )

    calculated_rr = (
        reward / risk
    )

    data["rr"] = round(
        calculated_rr,
        2
    )

    # ========================================================
    # DIRECTION VALIDATION
    # ========================================================

    if decision == "BUY":

        if sl >= entry:

            raise ValueError(
                "BUY stop loss must be below entry"
            )

        if main_target <= entry:

            raise ValueError(
                "BUY TP2 must be above entry"
            )

    if decision == "SELL":

        if sl <= entry:

            raise ValueError(
                "SELL stop loss must be above entry"
            )

        if main_target >= entry:

            raise ValueError(
                "SELL TP2 must be below entry"
            )

    # ========================================================
    # MINIMUM RR
    # ========================================================

    if calculated_rr < 1.5:

        data["decision"] = "WAIT"

        data["entry"] = None
        data["stop_loss"] = None
        data["take_profit"] = []
        data["rr"] = None

        data["wait_reason"] = (
            "The setup does not provide a realistic "
            "minimum risk/reward of 1:1.5 to TP2."
        )

        return data

    # ========================================================
    # MINIMUM SCORE
    # ========================================================

    if score < 4:

        data["decision"] = "WAIT"

        data["entry"] = None
        data["stop_loss"] = None
        data["take_profit"] = []
        data["rr"] = None

        data["wait_reason"] = (
            "The setup score is below the minimum "
            "actionable threshold of 4/10."
        )

        return data

    return data
    # ============================================================
# GEMINI ANALYSIS
# ============================================================

def analyze_charts():

    charts = get_chart_files()

    print("=" * 50)
    print("GEMINI EUR/USD SCALPING ANALYSIS")
    print("=" * 50)

    contents = []

    contents.append(
        SYSTEM_PROMPT
    )

    contents.append(
        "\nAnalyze the following EUR/USD charts together.\n"
    )

    # --------------------------------------------------------
    # 1H
    # --------------------------------------------------------

    contents.append(
        "CHART 1 — EUR/USD 1H"
    )

    contents.append(
        load_image(
            charts["1H"]
        )
    )

    # --------------------------------------------------------
    # 15M
    # --------------------------------------------------------

    contents.append(
        "CHART 2 — EUR/USD 15M"
    )

    contents.append(
        load_image(
            charts["15M"]
        )
    )

    # --------------------------------------------------------
    # 5M
    # --------------------------------------------------------

    contents.append(
        "CHART 3 — EUR/USD 5M"
    )

    contents.append(
        load_image(
            charts["5M"]
        )
    )

    # --------------------------------------------------------
    # 1M
    # --------------------------------------------------------

    contents.append(
        "CHART 4 — EUR/USD 1M"
    )

    contents.append(
        load_image(
            charts["1M"]
        )
    )

    contents.append(
        """
Now analyze all four charts together.

First establish HTF bias.

Then identify the best 5M setup.

Then use 1M for entry timing.

Calculate the 0-10 score.

Apply the hard safety rules.

Do not wait for a perfect setup.

Return JSON only.
"""
    )

    # ========================================================
    # RETRY
    # ========================================================

    for attempt in range(1, 4):

        try:

            print(
                f"Gemini analysis attempt "
                f"{attempt}/3"
            )

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=contents,

                config=types.GenerateContentConfig(

                    temperature=0.2,

                    response_mime_type="application/json",

                    response_schema={
                        "type": "OBJECT",

                        "properties": {

                            "decision": {
                                "type": "STRING"
                            },

                            "confidence_score": {
                                "type": "INTEGER"
                            },

                            "bias_htf": {
                                "type": "STRING"
                            },

                            "setup_type": {
                                "type": "STRING"
                            },

                            "entry": {
                                "type": "NUMBER"
                            },

                            "stop_loss": {
                                "type": "NUMBER"
                            },

                            "take_profit": {
                                "type": "ARRAY",

                                "items": {
                                    "type": "NUMBER"
                                }
                            },

                            "rr": {
                                "type": "NUMBER"
                            },

                            "reasoning": {
                                "type": "ARRAY",

                                "items": {
                                    "type": "STRING"
                                }
                            },

                            "invalidation": {
                                "type": "STRING"
                            },

                            "wait_reason": {
                                "type": "STRING"
                            }
                        },

                        "required": [
                            "decision",
                            "confidence_score",
                            "bias_htf",
                            "setup_type",
                            "entry",
                            "stop_loss",
                            "take_profit",
                            "rr",
                            "reasoning",
                            "invalidation",
                            "wait_reason"
                        ]
                    }
                )
            )

            raw = response.text

            print("\nRAW GEMINI RESPONSE:")
            print(raw)

            cleaned = clean_json_text(
                raw
            )

            data = json.loads(
                cleaned
            )

            data = validate_analysis(
                data
            )

            print(
                "\nFINAL DECISION:"
            )

            print(
                json.dumps(
                    data,
                    ensure_ascii=False,
                    indent=2
                )
            )

            return data

        except Exception as e:

            print(
                f"\nGemini attempt "
                f"{attempt} failed:"
            )

            print(
                str(e)
            )

            if attempt < 3:

                wait_time = (
                    30 * attempt
                )

                print(
                    f"Waiting "
                    f"{wait_time} seconds..."
                )

                time.sleep(
                    wait_time
                )

    raise RuntimeError(
        "Gemini analysis failed "
        "after 3 attempts."
    )


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    result = analyze_charts()

    print(
        "\n" + "=" * 50
    )

    print(
        "ANALYSIS COMPLETE"
    )

    print(
        "=" * 50
    )

    print(
        json.dumps(
            result,
            ensure_ascii=False,
            indent=2
        )
    )
