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

    print("Telegram message sent successfully.")


def format_signal(data):

    decision = data["decision"]

    current = data["current_price"]

    score = data["quality_score"]

    model = data["setup_model"]

    reason = data["reason"]

    invalidation = data["invalidation"]

    wait_for = data["what_to_wait_for"]

    if decision == "BUY":

        return f"""
🟢 EUR/USD — BUY

Current Price: {current}

Entry: {data["entry"]}
Stop Loss: {data["sl"]}

TP1: {data["tp1"]}
TP2: {data["tp2"]}

RR: 1:{data["rr"]:.2f}
Quality: {score:.0f}/100

Setup:
{model}

Reason:
{reason}

Invalidation:
{invalidation}

⚠️ Analysis only — no automatic trade execution.
""".strip()

    if decision == "SELL":

        return f"""
🔴 EUR/USD — SELL

Current Price: {current}

Entry: {data["entry"]}
Stop Loss: {data["sl"]}

TP1: {data["tp1"]}
TP2: {data["tp2"]}

RR: 1:{data["rr"]:.2f}
Quality: {score:.0f}/100

Setup:
{model}

Reason:
{reason}

Invalidation:
{invalidation}

⚠️ Analysis only — no automatic trade execution.
""".strip()

    return f"""
🟡 EUR/USD — WAIT

Current Price: {current}

Quality: {score:.0f}/100

What we are waiting for:
{wait_for}

Reason:
{reason}

Invalidation:
{invalidation}

⚠️ No trade signal currently.
""".strip()
