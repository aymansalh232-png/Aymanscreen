import os
import requests


TG_TOKEN = os.getenv("TG_TOKEN")
TG_CHAT_ID = os.getenv("TG_CHAT_ID")


def send_telegram(message):

    if not TG_TOKEN:
        raise RuntimeError(
            "TG_TOKEN is missing"
        )

    if not TG_CHAT_ID:
        raise RuntimeError(
            "TG_CHAT_ID is missing"
        )

    url = (
        f"https://api.telegram.org/bot"
        f"{TG_TOKEN}/sendMessage"
    )

    payload = {
        "chat_id": TG_CHAT_ID,
        "text": message,
    }

    response = requests.post(
        url,
        json=payload,
        timeout=30
    )

    response.raise_for_status()

    print(
        "Telegram message sent successfully."
    )


def format_signal(data):

    decision = data["decision"]

    score = data["confidence_score"]

    setup = data["setup_type"]

    reasoning = data.get(
        "reasoning",
        []
    )

    invalidation = data.get(
        "invalidation",
        ""
    )

    wait_reason = data.get(
        "wait_reason",
        ""
    )

    # =====================================================
    # BUY
    # =====================================================

    if decision == "BUY":

        entry = data["entry"]

        stop_loss = data["stop_loss"]

        take_profit = data["take_profit"]

        tp1 = (
            take_profit[0]
            if len(take_profit) > 0
            else None
        )

        tp2 = (
            take_profit[1]
            if len(take_profit) > 1
            else None
        )

        tp3 = (
            take_profit[2]
            if len(take_profit) > 2
            else None
        )

        reason_text = "\n".join(
            f"• {item}"
            for item in reasoning
        )

        tp3_text = ""

        if tp3 is not None:

            tp3_text = (
                f"\nTP3: {tp3}"
            )

        return f"""
🟢 EUR/USD — BUY

Entry: {entry}

Stop Loss: {stop_loss}

TP1: {tp1}
TP2: {tp2}{tp3_text}

RR: 1:{data["rr"]:.2f}

Confidence: {score}/10

Setup:
{setup}

Reason:
{reason_text}

Invalidation:
{invalidation}

⚠️ Analysis only — no automatic trade execution.
""".strip()

    # =====================================================
    # SELL
    # =====================================================

    if decision == "SELL":

        entry = data["entry"]

        stop_loss = data["stop_loss"]

        take_profit = data["take_profit"]

        tp1 = (
            take_profit[0]
            if len(take_profit) > 0
            else None
        )

        tp2 = (
            take_profit[1]
            if len(take_profit) > 1
            else None
        )

        tp3 = (
            take_profit[2]
            if len(take_profit) > 2
            else None
        )

        reason_text = "\n".join(
            f"• {item}"
            for item in reasoning
        )

        tp3_text = ""

        if tp3 is not None:

            tp3_text = (
                f"\nTP3: {tp3}"
            )

        return f"""
🔴 EUR/USD — SELL

Entry: {entry}

Stop Loss: {stop_loss}

TP1: {tp1}
TP2: {tp2}{tp3_text}

RR: 1:{data["rr"]:.2f}

Confidence: {score}/10

Setup:
{setup}

Reason:
{reason_text}

Invalidation:
{invalidation}

⚠️ Analysis only — no automatic trade execution.
""".strip()

    # =====================================================
    # WAIT
    # =====================================================

    reason_text = "\n".join(
        f"• {item}"
        for item in reasoning
    )

    return f"""
🟡 EUR/USD — WAIT

Confidence: {score}/10

Setup:
{setup}

Reason:
{reason_text}

What we are waiting for:
{wait_reason}

Invalidation:
{invalidation}

⚠️ No trade signal currently.
""".strip()
