import os
import json
import mt5_trader


TRADING_ENABLED = (
    os.getenv(
        "TRADING_ENABLED",
        "false"
    ).lower() == "true"
)

MIN_CONFIDENCE = float(
    os.getenv(
        "MIN_CONFIDENCE",
        "70"
    )
)


def parse_signal(ai_text):

    try:

        if isinstance(
            ai_text,
            dict
        ):
            return ai_text

        clean = (
            ai_text
            .replace(
                "```json",
                ""
            )
            .replace(
                "```",
                ""
            )
            .strip()
        )

        return json.loads(
            clean
        )

    except Exception as e:

        print(
            f"❌ Signal parsing error: {e}"
        )

        return {
            "decision": "WAIT",
            "confidence": 0,
            "reason": "Invalid signal"
        }


def validate_signal(signal):

    decision = str(
        signal.get(
            "decision",
            "WAIT"
        )
    ).upper()

    if decision not in [
        "BUY",
        "SELL",
        "WAIT"
    ]:
        return False

    confidence = float(
        signal.get(
            "confidence",
            0
        )
    )

    if decision == "WAIT":
        return True

    if confidence < MIN_CONFIDENCE:

        print(
            f"🛑 Confidence too low: "
            f"{confidence}"
        )

        return False

    required = [
        "entry",
        "sl",
        "tp1"
    ]

    for key in required:

        if signal.get(key) is None:

            print(
                f"❌ Missing {key}"
            )

            return False

    return True


def manage_trade(signal):

    print()
    print("==============================")
    print("🤖 TRADE MANAGER")
    print("==============================")

    signal = parse_signal(
        signal
    )

    decision = str(
        signal.get(
            "decision",
            "WAIT"
        )
    ).upper()

    confidence = float(
        signal.get(
            "confidence",
            0
        )
    )

    print(
        f"Decision   : {decision}"
    )

    print(
        f"Confidence : {confidence}%"
    )

    print(
        f"Entry      : {signal.get('entry')}"
    )

    print(
        f"Entry Zone : "
        f"{signal.get('entry_min')} - "
        f"{signal.get('entry_max')}"
    )

    print(
        f"SL         : {signal.get('sl')}"
    )

    print(
        f"TP1        : {signal.get('tp1')}"
    )

    print(
        f"TP2        : {signal.get('tp2')}"
    )

    print(
        f"Reason     : "
        f"{signal.get('reason')}"
    )

    if not validate_signal(
        signal
    ):

        print(
            "🛑 Signal rejected"
        )

        return False

    # =================================
    # WAIT
    # =================================

    if decision == "WAIT":

        print(
            "🟡 WAIT - no trade"
        )

        return True

    # =================================
    # ANALYSIS-ONLY MODE
    # =================================

    if not TRADING_ENABLED:

        print()
        print(
            "🟡 TRADING DISABLED"
        )

        print(
            f"Would execute: {decision}"
        )

        print(
            "No real order was sent."
        )

        return True

    # =================================
    # MT5
    # =================================

    try:

        positions = (
            mt5_trader.get_bot_positions()
        )

    except Exception as e:

        print(
            f"❌ Cannot read MT5 positions: {e}"
        )

        return False

    buy_positions = [
        p
        for p in positions
        if p.type ==
        mt5_trader.mt5.POSITION_TYPE_BUY
    ]

    sell_positions = [
        p
        for p in positions
        if p.type ==
        mt5_trader.mt5.POSITION_TYPE_SELL
    ]

    # =================================
    # BUY
    # =================================

    if decision == "BUY":

        if buy_positions:

            print(
                "🟢 BUY already exists"
            )

            return True

        if sell_positions:

            print(
                "🔄 Closing SELL first..."
            )

            if not (
                mt5_trader
                .close_all_bot_positions()
            ):

                print(
                    "❌ Failed closing SELL"
                )

                return False

        print(
            "🚀 Opening BUY..."
        )

        result = (
            mt5_trader.open_buy(
                sl=float(
                    signal["sl"]
                ),
                tp=float(
                    signal["tp1"]
                )
            )
        )

        if result:

            print(
                "✅ BUY opened"
            )

            return True

        print(
            "❌ BUY failed"
        )

        return False

    # =================================
    # SELL
    # =================================

    if decision == "SELL":

        if sell_positions:

            print(
                "🔴 SELL already exists"
            )

            return True

        if buy_positions:

            print(
                "🔄 Closing BUY first..."
            )

            if not (
                mt5_trader
                .close_all_bot_positions()
            ):

                print(
                    "❌ Failed closing BUY"
                )

                return False

        print(
            "🚀 Opening SELL..."
        )

        result = (
            mt5_trader.open_sell(
                sl=float(
                    signal["sl"]
                ),
                tp=float(
                    signal["tp1"]
                )
            )
        )

        if result:

            print(
                "✅ SELL opened"
            )

            return True

        print(
            "❌ SELL failed"
        )

        return False

    return False


if __name__ == "__main__":

    test = {
        "decision": "WAIT",
        "confidence": 80,
        "reason": "Testing only"
    }

    manage_trade(
        test
    )
