import os
import json

TRADING_ENABLED = os.getenv("TRADING_ENABLED", "false").lower() == "true"
MIN_CONFIDENCE = float(os.getenv("MIN_CONFIDENCE", "70"))


def normalize_signal(signal):
    """
    تحويل نتيجة Gemini إلى شكل موحد.
    """

    if isinstance(signal, str):
        try:
            signal = json.loads(signal)
        except Exception:
            return None

    if not isinstance(signal, dict):
        return None

    decision = str(signal.get("decision", "WAIT")).upper()

    if decision not in ["BUY", "SELL", "WAIT"]:
        decision = "WAIT"

    try:
        confidence = float(signal.get("confidence", 0))
    except Exception:
        confidence = 0

    result = {
        "decision": decision,
        "entry": signal.get("entry"),
        "entry_min": signal.get("entry_min"),
        "entry_max": signal.get("entry_max"),
        "sl": signal.get("sl"),
        "tp1": signal.get("tp1"),
        "tp2": signal.get("tp2"),
        "confidence": confidence,
        "reason": signal.get("reason", "")
    }

    return result


def manage_trade(signal):

    signal = normalize_signal(signal)

    if not signal:
        print("❌ Invalid signal")
        return

    decision = signal["decision"]
    confidence = signal["confidence"]

    print("\n==============================")
    print("TRADE MANAGER")
    print("==============================")
    print(f"Decision   : {decision}")
    print(f"Confidence : {confidence}%")
    print(f"Entry      : {signal['entry']}")
    print(f"Entry Min  : {signal['entry_min']}")
    print(f"Entry Max  : {signal['entry_max']}")
    print(f"SL         : {signal['sl']}")
    print(f"TP1        : {signal['tp1']}")
    print(f"TP2        : {signal['tp2']}")
    print(f"Reason     : {signal['reason']}")
    print("==============================")

    # WAIT
    if decision == "WAIT":
        print("⏳ WAIT - no trade")
        return

    # Confidence filter
    if confidence < MIN_CONFIDENCE:
        print(
            f"⚠️ Confidence {confidence}% "
            f"is below minimum {MIN_CONFIDENCE}%"
        )
        print("⏳ No trade")
        return

    # ==========================================
    # ANALYSIS ONLY MODE
    # ==========================================

    if not TRADING_ENABLED:

        print("\n📊 ANALYSIS MODE")
        print("🚫 Real trading is disabled")
        print("\nThis trade WOULD be executed:")

        if decision == "BUY":
            print("🟢 BUY")

        elif decision == "SELL":
            print("🔴 SELL")

        print(f"Entry : {signal['entry']}")
        print(f"SL    : {signal['sl']}")
        print(f"TP1   : {signal['tp1']}")
        print(f"TP2   : {signal['tp2']}")
        print(f"Confidence : {confidence}%")

        return

    # ==========================================
    # REAL TRADING
    # ==========================================

    print("⚠️ TRADING_ENABLED=true")

    try:
        import mt5_trader

    except Exception as e:
        print("❌ Could not load MT5")
        print(f"Error: {e}")
        return

    try:

        if not mt5_trader.initialize_mt5():
            print("❌ MT5 initialization failed")
            return

        if decision == "BUY":

            print("🟢 Opening BUY")

            result = mt5_trader.open_buy(
                sl=signal["sl"],
                tp=signal["tp2"]
            )

            print(f"MT5 result: {result}")

        elif decision == "SELL":

            print("🔴 Opening SELL")

            result = mt5_trader.open_sell(
                sl=signal["sl"],
                tp=signal["tp2"]
            )

            print(f"MT5 result: {result}")

    except Exception as e:

        print("❌ Trade execution error:")
        print(e)

    finally:

        try:
            mt5_trader.shutdown()
        except Exception:
            pass
