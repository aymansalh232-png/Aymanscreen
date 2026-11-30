import os
import re
import json
import mt5_trader


def extract_number(text, key):
    pattern = rf'"{key}"\s*:\s*(-?\d+(?:\.\d+)?)'
    match = re.search(pattern, text, re.IGNORECASE)

    if not match:
        return None

    return float(match.group(1))


def parse_signal(ai_text):
    """
    يتوقع من Gemini JSON مثل:

    {
      "decision": "BUY",
      "entry": 58320,
      "sl": 58050,
      "tp1": 58700,
      "tp2": 59000,
      "confidence": 80,
      "reason": "Liquidity sweep + MSS + FVG"
    }
    """

    try:
        # إزالة markdown code fences إن وجدت
        clean = ai_text.replace("```json", "").replace("```", "").strip()

        data = json.loads(clean)

        decision = str(data.get("decision", "WAIT")).upper()

        if decision not in ["BUY", "SELL", "WAIT"]:
            decision = "WAIT"

        return {
            "decision": decision,
            "entry": float(data["entry"]) if data.get("entry") is not None else None,
            "sl": float(data["sl"]) if data.get("sl") is not None else None,
            "tp1": float(data["tp1"]) if data.get("tp1") is not None else None,
            "tp2": float(data["tp2"]) if data.get("tp2") is not None else None,
            "confidence": float(data.get("confidence", 0)),
            "reason": str(data.get("reason", ""))
        }

    except Exception as e:
        print(f"❌ Signal parsing error: {e}")

        # محاولة احتياطية إذا Gemini أرسل نصًا غير JSON
        upper = ai_text.upper()

        if "BUY" in upper:
            decision = "BUY"
        elif "SELL" in upper:
            decision = "SELL"
        else:
            decision = "WAIT"

        return {
            "decision": decision,
            "entry": extract_number(ai_text, "entry"),
            "sl": extract_number(ai_text, "sl"),
            "tp1": extract_number(ai_text, "tp1"),
            "tp2": extract_number(ai_text, "tp2"),
            "confidence": extract_number(ai_text, "confidence") or 0,
            "reason": "Fallback parser"
        }


def validate_signal(signal):
    decision = signal["decision"]

    if decision == "WAIT":
        return True

    if signal["sl"] is None:
        print("❌ Missing SL")
        return False

    if signal["tp1"] is None:
        print("❌ Missing TP1")
        return False

    confidence = signal["confidence"]

    min_confidence = float(
        os.getenv("MIN_CONFIDENCE", "70")
    )

    if confidence < min_confidence:
        print(
            f"❌ Confidence too low: "
            f"{confidence} < {min_confidence}"
        )
        return False

    return True


def manage_trade(ai_text):

    print("\n==============================")
    print("🤖 TRADE MANAGER")
    print("==============================")

    signal = parse_signal(ai_text)

    print(f"Decision   : {signal['decision']}")
    print(f"Entry      : {signal['entry']}")
    print(f"SL         : {signal['sl']}")
    print(f"TP1        : {signal['tp1']}")
    print(f"TP2        : {signal['tp2']}")
    print(f"Confidence : {signal['confidence']}")
    print(f"Reason     : {signal['reason']}")

    if not validate_signal(signal):
        print("🛑 Signal rejected")
        return False

    decision = signal["decision"]

    # ==================================
    # WAIT
    # ==================================

    if decision == "WAIT":
        print("🟡 WAIT - no trade")
        return True

    # ==================================
    # CURRENT POSITIONS
    # ==================================

    positions = mt5_trader.get_bot_positions()

    buy_positions = [
        p for p in positions
        if p.type == mt5_trader.mt5.POSITION_TYPE_BUY
    ]

    sell_positions = [
        p for p in positions
        if p.type == mt5_trader.mt5.POSITION_TYPE_SELL
    ]

    # ==================================
    # BUY
    # ==================================

    if decision == "BUY":

        # يوجد BUY بالفعل
        if buy_positions:
            print("🟢 BUY already exists")
            return True

        # إذا يوجد SELL أغلقه أولاً
        if sell_positions:
            print("🔄 Closing existing SELL positions...")

            if not mt5_trader.close_all_bot_positions():
                print("❌ Failed to close SELL")
                return False

        print("🚀 Opening BUY...")

        result = mt5_trader.open_buy(
            sl=signal["sl"],
            tp=signal["tp1"]
        )

        if result:
            print("✅ BUY opened successfully")
            return True

        print("❌ BUY failed")
        return False

    # ==================================
    # SELL
    # ==================================

    if decision == "SELL":

        # يوجد SELL بالفعل
        if sell_positions:
            print("🔴 SELL already exists")
            return True

        # إذا يوجد BUY أغلقه أولاً
        if buy_positions:
            print("🔄 Closing existing BUY positions...")

            if not mt5_trader.close_all_bot_positions():
                print("❌ Failed to close BUY")
                return False

        print("🚀 Opening SELL...")

        result = mt5_trader.open_sell(
            sl=signal["sl"],
            tp=signal["tp1"]
        )

        if result:
            print("✅ SELL opened successfully")
            return True

        print("❌ SELL failed")
        return False

    print("🛑 Unknown decision")
    return False


if __name__ == "__main__":

    print("================================")
    print("AI TRADE MANAGER TEST")
    print("================================")

    test_signal = """
    {
      "decision": "WAIT",
      "confidence": 80,
      "reason": "No valid scalping setup"
    }
    """

    mt5_trader.initialize_mt5()

    try:
        manage_trade(test_signal)
    finally:
        mt5_trader.shutdown()
