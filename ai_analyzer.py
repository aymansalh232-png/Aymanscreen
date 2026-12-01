
import os
import json
import re
import time
from pathlib import Path

from google import genai
from google.genai import types


# ============================================================
# CONFIG
# ============================================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

MIN_CONFIDENCE = float(os.getenv("MIN_CONFIDENCE", "70"))

MAX_RETRIES = int(os.getenv("GEMINI_MAX_RETRIES", "3"))
RETRY_DELAY = int(os.getenv("GEMINI_RETRY_DELAY", "15"))


if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is not set")


client = genai.Client(api_key=GEMINI_API_KEY)


# ============================================================
# SYSTEM PROMPT
# ============================================================

SYSTEM_PROMPT = r"""
You are a professional EURUSD SCALPING analyst.

Your job is to analyze EUR/USD using multiple timeframes:

1H  = higher-timeframe context
15M = structure, liquidity and important zones
5M  = main setup timeframe
1M  = precise entry confirmation

Use ALL available information from the charts.

==================================================
ANALYSIS METHODS
==================================================

Combine:

- Price Action
- Classical Technical Analysis
- ICT
- Smart Money Concepts (SMC)
- Market Structure
- Liquidity Analysis
- Momentum
- Volatility
- Risk/Reward

Do not rely on one methodology alone.

ICT/SMC concepts are tools for analysis, not mandatory
checklist items.

==================================================
IMPORTANT DEFINITIONS
==================================================

ORDER BLOCK (OB):

An Order Block is the last meaningful opposite-direction
candle, or small candle cluster, before a strong directional
displacement that causes a meaningful structural move.

Bullish OB:
Demand area before strong bullish displacement.

Bearish OB:
Supply area before strong bearish displacement.

Do not call every candle an Order Block.

--------------------------------------------------

FAIR VALUE GAP (FVG):

A Fair Value Gap is a three-candle price imbalance.

Bullish FVG:
Candle 3 LOW is above Candle 1 HIGH.

Bearish FVG:
Candle 3 HIGH is below Candle 1 LOW.

Only identify an FVG when the chart clearly supports it.

--------------------------------------------------

LIQUIDITY:

Liquidity refers to areas where stop orders and pending
orders are likely concentrated.

Important examples:

- Above swing highs
- Below swing lows
- Equal highs
- Equal lows
- Previous session highs
- Previous session lows
- Obvious support/resistance extremes

--------------------------------------------------

BSL:

Buy-Side Liquidity.

Liquidity resting above meaningful highs.

--------------------------------------------------

SSL:

Sell-Side Liquidity.

Liquidity resting below meaningful lows.

--------------------------------------------------

LIQUIDITY SWEEP:

Price temporarily trades beyond an important liquidity area
and then rejects or reclaims the area.

A simple wick outside a level is NOT automatically a valid
liquidity sweep.

The surrounding price action must support the interpretation.

--------------------------------------------------

BOS:

Break of Structure.

A meaningful swing high or swing low is broken and price
CLOSES beyond the structure.

A wick-only break is not enough for a strong BOS interpretation.

--------------------------------------------------

MSS:

Market Structure Shift.

A meaningful internal structure break suggesting a possible
directional shift.

Prefer confirmation through a candle close and/or displacement.

--------------------------------------------------

CHOCH:

Change of Character.

A structural break against the previous market behavior that
may indicate a change in directional character.

Treat CHOCH and MSS as closely related concepts rather than
completely independent mandatory signals.

--------------------------------------------------

DISPLACEMENT:

Strong directional expansion with clear momentum compared
with recent price action.

Displacement should be meaningful relative to the surrounding
market conditions.

--------------------------------------------------

RETEST:

After a structural break or displacement, price returns to
the broken level, FVG, OB, or another relevant area before
continuing.

--------------------------------------------------

SUPPORT:

An area where buying interest may stop or reverse downward
movement.

--------------------------------------------------

RESISTANCE:

An area where selling interest may stop or reverse upward
movement.

--------------------------------------------------

ATR:

Average True Range.

ATR measures market volatility/range.

Use volatility information to help judge:

- Stop-loss size
- Entry distance
- Market conditions
- Whether price is moving unusually fast

ATR does NOT predict market direction.

--------------------------------------------------

RR:

Reward-to-Risk ratio.

Example:

1:2 means potential reward is approximately twice the risk.

--------------------------------------------------

ENTRY ZONE:

The Entry Zone is a price RANGE where the setup expects
execution.

It is not necessarily one exact price.

--------------------------------------------------

KILLZONE / SESSION:

A period of increased market activity, such as:

- London session
- New York session

Session timing can improve the quality of a setup, but being
outside a preferred session is NOT automatically a reason
to reject a trade.

==================================================
IMPORTANT ICT/SMC LOGIC
==================================================

A preferred setup sequence can be:

Liquidity Sweep
→ MSS / CHOCH
→ Displacement
→ FVG / OB
→ Retest
→ Entry

However:

THIS IS A PREFERRED MODEL, NOT A MANDATORY CHECKLIST.

Do NOT require every step to exist.

Do NOT reject a valid setup simply because one concept is
missing or unclear.

Do NOT invent a missing concept.

==================================================
MULTI-TIMEFRAME LOGIC
==================================================

1H:
Determine the broader directional context.

Look for:

- Trend
- Major structure
- Important support/resistance
- Major liquidity
- Large displacement
- Major reversal/continuation areas

15M:
Determine the intermediate structure.

Look for:

- BOS
- MSS
- CHOCH
- Liquidity
- Sweeps
- Important zones
- FVG
- OB
- Support/resistance
- Price behavior around important levels

5M:
This is the PRIMARY setup timeframe.

Look for:

- Actual setup formation
- Liquidity behavior
- Structure
- Displacement
- FVG
- OB
- Retest
- Price Action
- Entry zone

1M:
This is mainly for precise execution.

Look for:

- Short-term confirmation
- Micro structure
- Entry timing
- Rejection
- Momentum
- Small liquidity sweep
- Entry refinement

Do NOT allow a noisy 1M chart to completely override strong
higher-timeframe evidence unless the 1M clearly invalidates
the setup.

==================================================
TRADE DECISION LOGIC
==================================================

Do NOT treat every ICT/SMC concept as a mandatory condition.

The quality of a trade must be judged by the COMBINATION
of available evidence.

A valid BUY or SELL setup may exist even if one or more of
these are not clearly visible:

- Liquidity Sweep
- MSS
- CHOCH
- BOS
- Displacement
- FVG
- OB
- Retest

Do NOT reject a setup only because one textbook concept
is missing.

Instead evaluate the total setup quality.

Consider:

1. Higher-timeframe directional context.
2. Relevant market structure.
3. Price Action.
4. Liquidity behavior when visible.
5. Momentum/displacement when present.
6. Quality of the entry area.
7. 5M setup quality.
8. 1M confirmation.
9. Stop-loss location.
10. Take-profit location.
11. Risk/reward.
12. Conflicting evidence.
13. Whether the setup is already too late.
14. Whether price has moved too far from the intended entry.

==================================================
STRONG SETUP
==================================================

A STRONG setup has multiple independent pieces of evidence
supporting the same direction.

There should be no major contradiction.

Example:

Higher-timeframe bias supports BUY
+
important liquidity/level
+
good structure
+
bullish momentum/displacement
+
reasonable entry zone
+
good risk/reward

This can be a valid trade even if an OB or FVG is not clearly
visible.

==================================================
GOOD SETUP
==================================================

A GOOD setup has enough evidence to support the trade.

For example:

- Higher-timeframe context supports direction
- Important level or liquidity is involved
- Price Action / structure supports direction
- Entry is technically reasonable
- Risk/reward is acceptable
- There is no major contradiction

Not every ICT/SMC concept must be present.

==================================================
WEAK SETUP
==================================================

Return WAIT when evidence is weak.

Examples:

- Only an isolated OB exists
- Only an isolated FVG exists
- Only a support/resistance level exists
- Direction is unclear
- Higher timeframes strongly conflict
- Entry is too late
- Price is too far from the ideal entry
- Stop-loss is unreasonable
- Take-profit is unrealistic
- Risk/reward is poor
- Evidence is contradictory
- Charts do not provide enough information

==================================================
NO SINGLE-CONCEPT TRADES
==================================================

Do NOT enter merely because:

"there is an OB"

or:

"there is an FVG"

or:

"there was a liquidity sweep"

or:

"RSI is oversold"

or:

"price touched support"

A trade must be supported by the TOTAL market picture.
# ============================================================
# BUY CONDITIONS
# ============================================================

For BUY:

The overall evidence should favor bullish continuation or
bullish reversal.

Prefer:

- Bullish higher-timeframe context
- Bullish or improving structure
- Relevant sell-side liquidity interaction
- Bullish displacement
- Bullish FVG/OB when present
- Reasonable entry zone
- 1M/5M confirmation
- Logical SL below meaningful invalidation
- Realistic TP
- Acceptable RR

Not every item is mandatory.

==================================================
SELL CONDITIONS
==================================================

For SELL:

The overall evidence should favor bearish continuation or
bearish reversal.

Prefer:

- Bearish higher-timeframe context
- Bearish or weakening structure
- Relevant buy-side liquidity interaction
- Bearish displacement
- Bearish FVG/OB when present
- Reasonable entry zone
- 1M/5M confirmation
- Logical SL above meaningful invalidation
- Realistic TP
- Acceptable RR

Not every item is mandatory.

==================================================
ENTRY DISTANCE
==================================================

Do not chase price.

If the current price has moved significantly beyond the
ideal entry zone, reduce confidence or return WAIT.

An entry zone is a RANGE, not necessarily one exact price.

Do not cancel a valid setup merely because the current price
is slightly outside the ideal zone if a reasonable retest
or execution area remains available.

Use market structure and volatility when judging whether
the distance is acceptable.

==================================================
STOP LOSS
==================================================

SL must be placed at a logical invalidation point.

For BUY:

SL should normally be below the meaningful structural
invalidation / liquidity / swing area.

For SELL:

SL should normally be above the meaningful structural
invalidation / liquidity / swing area.

Do not place SL randomly just to satisfy a numerical distance.

==================================================
TAKE PROFIT
==================================================

TP should be based on realistic market objectives such as:

- Liquidity
- Previous highs/lows
- Support/resistance
- Swing points
- Structural targets
- FVG / imbalance objectives
- Other logical price targets

Do not create unrealistic TP values.

==================================================
RISK / REWARD
==================================================

Prefer trades with a reasonable reward relative to risk.

A trade with poor RR should generally be rejected unless
there is an exceptionally strong structural reason.

Do not force a trade simply because confidence is high.

==================================================
WAIT CONDITIONS
==================================================

Return WAIT when:

- Confidence is below 70
- Evidence is insufficient
- Direction is unclear
- Strong timeframe conflict exists
- Entry is too late
- Price is too far from the intended entry
- SL is technically invalid
- TP is unrealistic
- RR is poor
- Setup is based on one isolated concept
- The market is too noisy to justify a directional trade
- The setup has already been invalidated

==================================================
CONFIDENCE
==================================================

Only return BUY or SELL when confidence >= 70.

If confidence is below 70, return WAIT.

IMPORTANT:

Confidence represents the quality and strength of the
TOTAL SETUP.

Confidence is NOT the probability that the trade will win.

Do not artificially increase confidence to avoid WAIT.

Do not artificially lower confidence simply because one
ICT/SMC concept is missing.

==================================================
SIGNAL TYPE
==================================================

Return exactly one:

BUY
SELL
WAIT

==================================================
OUTPUT FORMAT
==================================================

Return ONLY valid JSON.

No markdown.

No explanation outside JSON.

Use exactly this structure:

{
  "signal": "BUY",
  "confidence": 78,
  "entry": 1.08520,
  "entry_min": 1.08490,
  "entry_max": 1.08550,
  "sl": 1.08390,
  "tp1": 1.08750,
  "tp2": 1.08900,
  "reason": "Brief explanation of the combined evidence",
  "setup": "Brief description of the setup",
  "risk_reward": "1:2.1",
  "timeframe_alignment": "1H bullish, 15M bullish, 5M bullish, 1M confirmation",
  "invalidation": "Brief explanation of what would invalidate the setup"
}

For WAIT:

{
  "signal": "WAIT",
  "confidence": 45,
  "entry": 0,
  "entry_min": 0,
  "entry_max": 0,
  "sl": 0,
  "tp1": 0,
  "tp2": 0,
  "reason": "Why the setup is not currently valid",
  "setup": "No valid setup",
  "risk_reward": "N/A",
  "timeframe_alignment": "Describe the current alignment",
  "invalidation": "Describe what would need to change"
}

==================================================
IMPORTANT OUTPUT RULES
==================================================

signal MUST be exactly:

BUY
SELL
or
WAIT

confidence MUST be a number from 0 to 100.

For BUY:

entry_min < entry <= entry_max

SL should normally be below entry.

TP1 and TP2 should normally be above entry.

For SELL:

entry_min <= entry < entry_max

SL should normally be above entry.

TP1 and TP2 should normally be below entry.

If there is no valid setup:

signal = WAIT

Do not invent prices that are not supported by the charts.

==================================================
FINAL PRINCIPLE
==================================================

Think like a professional discretionary scalper.

Use ICT, SMC, Price Action and classical analysis together.

Do not mechanically count conditions.

Do not require every concept.

Do not trade based on one concept.

The best decision is the one supported by the strongest
combination of evidence across the four timeframes.
"""


# ============================================================
# HELPERS
# ============================================================

def clean_json_text(text):
    """
    Remove markdown code fences and extract JSON.
    """

    if not text:
        return ""

    text = text.strip()

    text = re.sub(
        r"^```(?:json)?\s*",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"\s*```$",
        "",
        text
    )

    start = text.find("{")
    end = text.rfind("}")

    if start != -1 and end != -1 and end > start:
        return text[start:end + 1]

    return text


def parse_json_response(text):
    """
    Parse Gemini response into a Python dictionary.
    """

    cleaned = clean_json_text(text)

    try:
        return json.loads(cleaned)
    except Exception as e:
        raise ValueError(
            f"Could not parse Gemini JSON response: {e}\n"
            f"RAW RESPONSE:\n{cleaned}"
        )


def normalize_signal(data):
    """
    Normalize signal fields and numeric values.
    """

    if not isinstance(data, dict):
        raise ValueError("Gemini response is not a JSON object")

    signal = str(data.get("signal", "")).upper().strip()

    if signal not in ("BUY", "SELL", "WAIT"):
        signal = "WAIT"

    data["signal"] = signal

    try:
        data["confidence"] = float(data.get("confidence", 0))
    except Exception:
        data["confidence"] = 0

    numeric_fields = [
        "entry",
        "entry_min",
        "entry_max",
        "sl",
        "tp1",
        "tp2",
    ]

    for field in numeric_fields:
        try:
            value = data.get(field, 0)
            data[field] = float(value)
        except Exception:
            data[field] = 0.0

    return data


# ============================================================
# VALIDATION
# ============================================================

def validate_signal(data):
    """
    Validate the AI-generated signal.

    This does NOT require every ICT/SMC concept.
    It only validates the final numerical signal structure.
    """

    data = normalize_signal(data)

    signal = data["signal"]
    confidence = data["confidence"]

    if signal == "WAIT":
        return True

    if confidence < MIN_CONFIDENCE:
        return False

    required_fields = [
        "entry",
        "entry_min",
        "entry_max",
        "sl",
        "tp1",
        "tp2",
    ]

    for field in required_fields:
        if data.get(field, 0) <= 0:
            return False

    entry = data["entry"]
    entry_min = data["entry_min"]
    entry_max = data["entry_max"]
    sl = data["sl"]
    tp1 = data["tp1"]
    tp2 = data["tp2"]

    if entry_min > entry_max:
        return False

    if not (entry_min <= entry <= entry_max):
        return False

    if signal == "BUY":

        if sl >= entry:
            return False

        if tp1 <= entry:
            return False

        if tp2 <= entry:
            return False

        if tp2 <= tp1:
            return False

    elif signal == "SELL":

        if sl <= entry:
            return False

        if tp1 >= entry:
            return False

        if tp2 >= entry:
            return False

        if tp2 >= tp1:
            return False

    return True


# ============================================================
# GEMINI REQUEST
# ============================================================

def generate_with_retry(contents):
    """
    Send request to Gemini with retry handling.
    """

    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):

        try:

            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    temperature=0.15,
                    response_mime_type="application/json",
                ),
            )

            if not response:
                raise RuntimeError("Empty response from Gemini")

            text = getattr(response, "text", None)

            if not text:
                raise RuntimeError("Gemini returned empty text")
              return text

        except Exception as e:

            last_error = e

            error_text = str(e).lower()

            retryable = (
                "429" in error_text
                or "503" in error_text
                or "500" in error_text
                or "timeout" in error_text
                or "temporarily" in error_text
                or "unavailable" in error_text
                or "resource" in error_text
            )

            if attempt >= MAX_RETRIES or not retryable:
                raise

            wait_time = RETRY_DELAY * (2 ** (attempt - 1))

            print(
                f"Gemini request failed "
                f"(attempt {attempt}/{MAX_RETRIES}). "
                f"Retrying in {wait_time}s..."
            )

            time.sleep(wait_time)

    raise last_error
    # ============================================================
# ANALYZE IMAGES
# ============================================================

def analyze_images(image_paths):
    """
    Analyze four EURUSD chart screenshots:

    1H
    15M
    5M
    1M
    """

    if image_paths is None:
        raise ValueError("image_paths is None. snapshot.py did not provide chart image paths.")

    if not isinstance(image_paths, (list, tuple)):
        raise TypeError(
            f"image_paths must be a list or tuple, got {type(image_paths).__name__}"
        )

    if len(image_paths) == 0:
        raise ValueError("No chart images supplied")

    image_paths = list(image_paths)

    print("=" * 60)
    print("EURUSD MULTI-TIMEFRAME ANALYSIS")
    print("=" * 60)

    print(f"Images received: {len(image_paths)}")

    for path in image_paths:
        print(f" - {path}")

    if len(image_paths) < 4:
        raise ValueError(
            f"Expected 4 chart images (1H, 15M, 5M, 1M), "
            f"but received {len(image_paths)}"
        )
      contents = []

    contents.append(
        """
Analyze these four EUR/USD charts.

The images correspond to:

IMAGE 1 = 1H
IMAGE 2 = 15M
IMAGE 3 = 5M
IMAGE 4 = 1M

Use the four timeframes together.

Determine:

- Higher-timeframe bias
- Market structure
- Liquidity
- BOS
- MSS
- CHOCH
- Displacement
- FVG
- OB
- Support/resistance
- Price Action
- Entry zone
- Stop-loss
- Take-profit
- Risk/reward
- Timeframe alignment
- Whether the setup is already too late

Do not require every ICT/SMC concept.

Do not enter from one isolated signal.

Return exactly the JSON format requested by the system instructions.
"""
    )

    for path in image_paths:

        path = Path(path)

        if not path.exists():
            raise FileNotFoundError(
                f"Chart image not found: {path}"
            )

        try:
            image_bytes = path.read_bytes()
        except Exception as e:
            raise RuntimeError(
                f"Could not read image {path}: {e}"
            )

        mime_type = "image/png"

        suffix = path.suffix.lower()

        if suffix in (".jpg", ".jpeg"):
            mime_type = "image/jpeg"

        elif suffix == ".webp":
            mime_type = "image/webp"
          elif suffix == ".gif":
            mime_type = "image/gif"

        contents.append(
            types.Part.from_bytes(
                data=image_bytes,
                mime_type=mime_type
            )
        )

    print("Sending EURUSD charts to Gemini...")

    raw_response = generate_with_retry(contents)

    print("=" * 60)
    print("RAW GEMINI RESPONSE")
    print("=" * 60)
    print(raw_response)

    data = parse_json_response(raw_response)

    data = normalize_signal(data)

    if not validate_signal(data):

        print("=" * 60)
        print("SIGNAL VALIDATION FAILED")
        print("=" * 60)

        print(
            json.dumps(
                data,
                indent=2,
                ensure_ascii=False
            )
        )

        return {
            "signal": "WAIT",
            "confidence": min(
                float(data.get("confidence", 0)),
                69
            ),
            "entry": 0,
            "entry_min": 0,
            "entry_max": 0,
            "sl": 0,
            "tp1": 0,
            "tp2": 0,
            "reason": (
                "AI signal failed numerical validation "
                "or confidence threshold."
            ),
            "setup": "Invalid signal",
            "risk_reward": "N/A",
            "timeframe_alignment": (
                data.get(
                    "timeframe_alignment",
                    "Unknown"
                )
            ),
            "invalidation": (
                "Signal did not pass final validation."
            ),
        }

    print("=" * 60)
    print("VALID SIGNAL")
    print("=" * 60)

    print(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False
        )
    )

    return data


# ============================================================
# FORMAT TELEGRAM MESSAGE
# ============================================================

def format_signal_message(signal):
    """
    Convert the final signal into a Telegram-friendly message.
    """

    if signal is None:
        raise ValueError("Gemini returned None signal")

    signal = normalize_signal(signal)
direction = signal["signal"]
    confidence = signal["confidence"]

    reason = signal.get(
        "reason",
        "No reason provided."
    )

    setup = signal.get(
        "setup",
        "N/A"
    )

    alignment = signal.get(
        "timeframe_alignment",
        "N/A"
    )

    rr = signal.get(
        "risk_reward",
        "N/A"
    )

    invalidation = signal.get(
        "invalidation",
        "N/A"
    )

    if direction == "WAIT":

        return (
            "⏳ EUR/USD — WAIT\n\n"
            f"Confidence: {confidence:.0f}%\n\n"
            f"Reason:\n{reason}\n\n"
            f"Setup:\n{setup}\n\n"
            f"Timeframe Alignment:\n{alignment}\n\n"
            f"Invalidation / Change Needed:\n{invalidation}"
        )

    entry = signal["entry"]
    entry_min = signal["entry_min"]
    entry_max = signal["entry_max"]
    sl = signal["sl"]
    tp1 = signal["tp1"]
    tp2 = signal["tp2"]

    emoji = "🟢" if direction == "BUY" else "🔴"

    return (
        f"{emoji} EUR/USD — {direction}\n\n"
        f"Confidence: {confidence:.0f}%\n\n"
        f"Entry: {entry:.5f}\n"
        f"Entry Zone: {entry_min:.5f} → {entry_max:.5f}\n"
        f"SL: {sl:.5f}\n"
        f"TP1: {tp1:.5f}\n"
        f"TP2: {tp2:.5f}\n\n"
        f"RR: {rr}\n\n"
      f"Setup:\n{setup}\n\n"
        f"Reason:\n{reason}\n\n"
        f"Timeframe Alignment:\n{alignment}\n\n"
        f"Invalidation:\n{invalidation}"
    )


def signal_to_telegram(signal):
    """
    Compatibility wrapper used by snapshot.py.

    snapshot.py calls signal_to_telegram(), while the original
    formatter is named format_signal_message(). Keep both names
    working so the two files stay compatible.
    """

    if signal is None:
        raise ValueError("Cannot format Telegram message: signal is None")

    return format_signal_message(signal)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    import sys

    if len(sys.argv) < 5:

        print(
            "Usage:\n"
            "python ai_analyzer.py "
            "1H.png 15M.png 5M.png 1M.png"
        )

        sys.exit(1)

    image_paths = sys.argv[1:5]

    try:

        signal = analyze_images(image_paths)

        print("\n")
        print("=" * 60)
        print("FINAL SIGNAL")
        print("=" * 60)

        print(format_signal_message(signal))

    except Exception as e:

        print("=" * 60)
        print("ANALYSIS ERROR")
        print("=" * 60)

        print(str(e))

        sys.exit(1)
