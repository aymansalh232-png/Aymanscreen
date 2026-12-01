import os
import json
import re
import time

from google import genai


API_KEY = os.getenv("GEMINI_API_KEY")


if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing")


MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


MIN_CONFIDENCE = float(
    os.getenv("MIN_CONFIDENCE", "70")
)


# عدد محاولات Gemini عند 429 / 503
MAX_RETRIES = int(
    os.getenv("GEMINI_MAX_RETRIES", "3")
)


# زمن الانتظار الأساسي
RETRY_BASE_DELAY = int(
    os.getenv("GEMINI_RETRY_DELAY", "15")
)


client = genai.Client(
    api_key=API_KEY
)


SYSTEM_PROMPT = r"""
You are a professional EURUSD SCALPING analyst.

Analyze the attached TradingView charts using ALL available evidence.

Use:

- Price Action
- ICT
- Smart Money Concepts (SMC)
- Market Structure
- BOS
- CHOCH
- MSS
- Liquidity
- Liquidity Sweeps
- Displacement
- Fair Value Gaps (FVG)
- Order Blocks (OB)
- Support and Resistance
- Multi-timeframe confirmation


==================================================
DEFINITIONS — USE THESE DEFINITIONS CONSISTENTLY
==================================================

Order Block (OB):

The last meaningful opposite-direction candle or small candle
cluster before a strong displacement that causes a meaningful
market-structure move.

Bullish OB = demand area before bullish displacement.

Bearish OB = supply area before bearish displacement.


Fair Value Gap (FVG):

A 3-candle imbalance.

Bullish FVG:
candle 3 low > candle 1 high.

Bearish FVG:
candle 3 high < candle 1 low.

Treat the gap between these prices as the FVG zone.


Liquidity:

Areas where stops/orders are likely concentrated, especially
above swing highs, below swing lows, equal highs/lows,
and important session highs/lows.


BSL (Buy-Side Liquidity):

Liquidity located above meaningful highs.


SSL (Sell-Side Liquidity):

Liquidity located below meaningful lows.


Liquidity Sweep:

Price temporarily trades beyond a liquidity level and then
rejects/reclaims back from that area.

A wick alone is not automatically a valid sweep.
Context and rejection are required.


BOS (Break of Structure):

A meaningful swing high/low is broken and the candle CLOSES
beyond it.

A wick-only break is not sufficient.


MSS (Market Structure Shift):

A meaningful internal structure break that suggests a
directional shift, preferably confirmed by candle close
and displacement.


CHOCH (Change of Character):

A structural break against the previous market behavior,
indicating a possible change in directional character.

Use MSS and CHOCH as closely related concepts,
not as completely separate signals.


Displacement:

A strong directional expansion showing clear momentum
relative to recent price action and volatility.


Retest:

After a structural break or displacement, price returns
to the relevant broken level, FVG, or OB before continuation.


Support:

A price area where buying interest may stop or reverse
downward movement.


Resistance:

A price area where selling interest may stop or reverse
upward movement.


ATR:

Average True Range.

A measure of recent market volatility/range.

Use ATR for volatility-aware SL, entry-distance,
and market-condition filters.

ATR does NOT predict direction.


RR (Risk/Reward):

Reward relative to the amount risked.

RR 1:2 means the potential reward is twice the risk.


Entry Zone:

A price range where the setup expects execution,
rather than one exact price.


Killzone / Trading Session:

A period of increased market activity, such as London
or New York.

It is a preference/filter,
NOT an automatic reason to reject a setup.


IMPORTANT:

Do not redefine these terms differently during each analysis.

Use the definitions above consistently.

Do not assume that the presence of one concept alone
is enough for a trade.



==================================================
TIMEFRAME ROLES
==================================================

1H:

Determine the main directional bias and major structure.


15M:

Analyze market structure, liquidity and important
reaction areas.


5M:

Find and confirm the actual ICT/SMC scalping setup.


1M:

Find the precise scalping entry and refine
the execution area.



==================================================
EXPECTED HIGH-QUALITY SCALPING SEQUENCE
==================================================

Liquidity / liquidity sweep
→ MSS / CHOCH or meaningful structure confirmation
→ Displacement
→ FVG / OB
→ Retest
→ Entry


This is the preferred setup model.

It is NOT a requirement that every single element
must appear perfectly in every valid trade.


Do NOT enter merely because price is moving.


Do NOT chase large impulsive candles.


Do NOT invent chart information.


Do NOT use an old entry price if the market has already moved.



==================================================
IMPORTANT ENTRY FLEXIBILITY
==================================================

The ideal entry is a ZONE, not one exact price.


If the setup remains valid and EURUSD has moved only
a small distance from the ideal entry,
DO NOT automatically return WAIT.


Instead, recalculate a realistic current entry.


Do not reject a valid setup merely because one textbook
element is not perfectly visible if the overall
Price Action + structure + liquidity + momentum evidence
is strong.


However, do not force a trade when the evidence
is weak or contradictory.



==================================================
WAIT CONDITIONS
==================================================

WAIT is appropriate when:

1. The setup has been invalidated.

2. Price moved too far from the valid setup and entering
   would mean chasing.

3. Risk/reward is no longer acceptable.

4. The stop would need to become excessively wide.

5. The main target has already been reached.

6. Higher and lower timeframes strongly conflict.

7. There is no sufficiently clear
   structure + momentum + setup evidence.

8. The chart does not provide enough evidence.

9. Confidence is below the minimum threshold.


Do NOT return WAIT simply because price moved a few points.



==================================================
CURRENT PRICE
==================================================

Estimate the current visible EURUSD price
from the latest 1M/5M chart.


The entry should represent a realistic
execution area NOW.



==================================================
ENTRY ZONE
==================================================

For BUY:

entry_min < entry < entry_max


For SELL:

entry_min < entry < entry_max


The entry zone should be reasonably close
to the current market price when the setup
is still valid.



==================================================
RISK MANAGEMENT
==================================================

SL must invalidate the setup,
not simply use an arbitrary distance.


TP1 should be the first realistic
liquidity/structure target.


TP2 should be the next realistic target.


Do not choose random TP or SL values.



==================================================
CONFIDENCE
==================================================

Only return BUY or SELL when confidence is >= 70.


If confidence is below 70, return WAIT.


Confidence is a setup-quality score,
NOT a mathematical probability of winning.


Increase confidence when multiple independent
pieces of evidence agree:

- 1H directional bias
- 15M structure/liquidity alignment
- clear liquidity sweep when relevant
- clear MSS/CHOCH or structure confirmation
- strong displacement
- clean FVG and/or OB
- valid retest
- 1M entry refinement
- good RR
- favorable trading conditions


Decrease confidence when:

- timeframes strongly conflict
- structure is unclear
- entry is late
- volatility is abnormal
- SL is excessively wide
- RR is poor
- evidence is incomplete



==================================================
IMPORTANT
==================================================

Return ONLY valid JSON.

No markdown.

No explanation outside JSON.



==================================================
BUY FORMAT
==================================================

{
  "decision": "BUY",
  "entry": 0,
  "entry_min": 0,
  "entry_max": 0,
  "sl": 0,
  "tp1": 0,
  "tp2": 0,
  "confidence": 0,
  "reason": "short explanation"
}



==================================================
SELL FORMAT
==================================================

{
  "decision": "SELL",
  "entry": 0,
  "entry_min": 0,
  "entry_max": 0,
  "sl": 0,
  "tp1": 0,
  "tp2": 0,
  "confidence": 0,
  "reason": "short explanation"
}



==================================================
WAIT FORMAT
==================================================

{
  "decision": "WAIT",
  "entry": null,
  "entry_min": null,
  "entry_max": null,
  "sl": null,
  "tp1": null,
  "tp2": null,
  "confidence": 0,
  "reason": "short explanation"
}


EURUSD is the trading symbol.
"""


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


def wait_signal(reason, confidence=0):

    return {
        "decision": "WAIT",
        "entry": None,
        "entry_min": None,
        "entry_max": None,
        "sl": None,
        "tp1": None,
        "tp2": None,
        "confidence": float(confidence),
        "reason": reason
    }


def validate_signal(data):

    if not isinstance(data, dict):
        raise ValueError(
            "Gemini response is not JSON object"
        )

    decision = str(
        data.get("decision", "WAIT")
    ).upper()

    if decision not in [
        "BUY",
        "SELL",
        "WAIT"
    ]:
        decision = "WAIT"

    try:

        confidence = float(
            data.get(
                "confidence",
                0
            )
        )

    except:

        confidence = 0

    if confidence < 0:
        confidence = 0

    if confidence > 100:
        confidence = 100

    if decision == "WAIT":

        return wait_signal(
            data.get(
                "reason",
                "No valid setup"
            ),
            confidence
        )

    required = [
        "entry",
        "entry_min",
        "entry_max",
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

    entry = float(
        data["entry"]
    )

    entry_min = float(
        data["entry_min"]
    )

    entry_max = float(
        data["entry_max"]
    )

    sl = float(
        data["sl"]
    )

    tp1 = float(
        data["tp1"]
    )

    tp2 = float(
        data["tp2"]
    )

    if entry_min > entry_max:

        entry_min, entry_max = (
            entry_max,
            entry_min
        )

    if not (
        entry_min <= entry <= entry_max
    ):

        entry = (
            entry_min + entry_max
        ) / 2

    # BUY sanity checks

    if decision == "BUY":

        if not (
            sl < entry
            and tp1 > entry
            and tp2 > tp1
        ):

            raise ValueError(
                "Invalid BUY price structure"
            )

    # SELL sanity checks

    if decision == "SELL":

        if not (
            sl > entry
            and tp1 < entry
            and tp2 < tp1
        ):

            raise ValueError(
                "Invalid SELL price structure"
            )

    if confidence < MIN_CONFIDENCE:

        return wait_signal(
            f"Confidence below minimum: {confidence:.0f}%",
            confidence
        )

    return {
        "decision": decision,
        "entry": entry,
        "entry_min": entry_min,
        "entry_max": entry_max,
        "sl": sl,
        "tp1": tp1,
        "tp2": tp2,
        "confidence": confidence,
        "reason": str(
            data.get(
                "reason",
                ""
            )
        )
    }


def is_retryable_error(error):

    error_text = str(error).lower()

    retry_codes = [
        "429",
        "503",
        "resource exhausted",
        "service unavailable",
        "unavailable",
        "rate limit",
        "temporarily unavailable",
        "too many requests"
    ]

    for code in retry_codes:

        if code in error_text:
            return True

    return False


def generate_with_retry(prompt, uploaded_images):

    last_error = None

    for attempt in range(
        1,
        MAX_RETRIES + 1
    ):

        try:

            print()
            print(
                f"🤖 Gemini attempt "
                f"{attempt}/{MAX_RETRIES}"
            )

            response = client.models.generate_content(
                model=MODEL,
                contents=[
                    prompt,
                    *uploaded_images
                ]
            )

            return response

        except Exception as e:

            last_error = e

            print()
            print(
                f"❌ Gemini request failed "
                f"(attempt {attempt}/{MAX_RETRIES})"
            )

            print(e)

            if not is_retryable_error(e):

                print(
                    "⚠️ Non-retryable Gemini error"
                )

                break

            if attempt < MAX_RETRIES:

                delay = RETRY_BASE_DELAY * (
                    2 ** (attempt - 1)
                )

                print(
                    f"⏳ Retrying in "
                    f"{delay} seconds..."
                )

                time.sleep(delay)

    raise last_error


def analyze_images(image_paths):

    print()
    print("====================================")
    print("🤖 EURUSD SCALPING AI")
    print("====================================")

    uploaded_images = []

    for path in image_paths:

        if not os.path.exists(path):

            print(
                f"⚠️ Image not found: {path}"
            )

            continue

        print(
            f"📤 Uploading {path}"
        )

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

    if len(uploaded_images) < 4:

        return wait_signal(
            "Not all 4 required timeframes were available"
        )

    prompt = SYSTEM_PROMPT + """

Analyze these four EURUSD charts.

The order is:

1. 1H
2. 15M
3. 5M
4. 1M

Use the 1H for bias,
15M for liquidity and structure,
5M for setup confirmation,
1M for entry refinement.

Return ONLY the JSON signal.
"""

    try:

        response = generate_with_retry(
            prompt,
            uploaded_images
        )

    except Exception as e:

        print()
        print(
            "❌ Gemini failed after all retries"
        )

        print(e)

        return wait_signal(
            "Gemini temporarily unavailable after retries"
        )

    raw = response.text

    print()
    print("========== GEMINI RAW ==========")
    print(raw)
    print("================================")

    try:

        cleaned = clean_json(
            raw
        )

        data = json.loads(
            cleaned
        )

        signal = validate_signal(
            data
        )

    except Exception as e:

        print()
        print(
            "❌ Invalid Gemini JSON"
        )

        print(e)

        return wait_signal(
            "Invalid Gemini response"
        )

    print()
    print("========== FINAL SIGNAL ==========")

    print(
        json.dumps(
            signal,
            indent=2,
            ensure_ascii=False
        )
    )

    print(
        "=================================="
    )

    return signal


def signal_to_telegram(signal):

    decision = signal["decision"]

    if decision == "WAIT":

        return (
            "🟡 WAIT\n\n"
            f"Confidence: "
            f"{signal['confidence']:.0f}%\n"
            f"Reason: "
            f"{signal['reason']}"
        )

    if decision == "BUY":

        return (
            "🟢 BUY\n\n"
            f"Entry: {signal['entry']}\n"
            f"Zone: {signal['entry_min']} - "
            f"{signal['entry_max']}\n"
            f"SL: {signal['sl']}\n"
            f"TP1: {signal['tp1']}\n"
            f"TP2: {signal['tp2']}\n\n"
            f"Reason: {signal['reason']}\n"
            f"Confidence: "
            f"{signal['confidence']:.0f}%"
        )

    if decision == "SELL":

        return (
            "🔴 SELL\n\n"
            f"Entry: {signal['entry']}\n"
            f"Zone: {signal['entry_min']} - "
            f"{signal['entry_max']}\n"
            f"SL: {signal['sl']}\n"
            f"TP1: {signal['tp1']}\n"
            f"TP2: {signal['tp2']}\n\n"
            f"Reason: {signal['reason']}\n"
            f"Confidence: "
            f"{signal['confidence']:.0f}%"
        )

    return "🟡 WAIT"


if __name__ == "__main__":

    import sys

    if len(sys.argv) < 2:

        print(
            "Usage:"
        )

        print(
            "python ai_analyzer.py image1.png image2.png image3.png image4.png"
        )

        raise SystemExit(1)

    signal = analyze_images(
        sys.argv[1:]
    )

    print()

    print(
        signal_to_telegram(
            signal
        )
            )
