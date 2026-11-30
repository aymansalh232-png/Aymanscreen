import os
import MetaTrader5 as mt5


# =========================================================
# SETTINGS
# =========================================================

MT5_LOGIN = int(
    os.getenv("MT5_LOGIN", "0")
)

MT5_PASSWORD = os.getenv(
    "MT5_PASSWORD"
)

MT5_SERVER = os.getenv(
    "MT5_SERVER"
)

MT5_PATH = os.getenv(
    "MT5_PATH"
)

SYMBOL = os.getenv(
    "MT5_SYMBOL",
    "BTCUSD"
)

LOT = float(
    os.getenv(
        "MT5_LOT",
        "0.01"
    )
)

MAGIC = int(
    os.getenv(
        "MT5_MAGIC",
        "26012026"
    )
)

DEVIATION = int(
    os.getenv(
        "MT5_DEVIATION",
        "20"
    )
)


# =========================================================
# CONNECT
# =========================================================

def connect_mt5():

    print("🔌 Connecting to MetaTrader 5...")

    try:

        if MT5_PATH:

            connected = mt5.initialize(
                MT5_PATH,
                login=MT5_LOGIN,
                password=MT5_PASSWORD,
                server=MT5_SERVER,
                timeout=60000
            )

        else:

            connected = mt5.initialize(
                login=MT5_LOGIN,
                password=MT5_PASSWORD,
                server=MT5_SERVER,
                timeout=60000
            )

        if not connected:

            print(
                "❌ MT5 initialize failed"
            )

            print(
                "Error:",
                mt5.last_error()
            )

            return False

        print(
            "✅ MT5 connected"
        )

        account = mt5.account_info()

        if account:

            print(
                f"👤 Login: {account.login}"
            )

            print(
                f"💰 Balance: {account.balance}"
            )

            print(
                f"💵 Equity: {account.equity}"
            )

            print(
                f"🏦 Server: {account.server}"
            )

        return True

    except Exception as e:

        print(
            "❌ MT5 connection error:"
        )

        print(e)

        return False


# =========================================================
# SYMBOL
# =========================================================

def prepare_symbol():

    symbol_info = mt5.symbol_info(
        SYMBOL
    )

    if symbol_info is None:

        print(
            f"❌ Symbol not found: {SYMBOL}"
        )

        return False

    if not symbol_info.visible:

        print(
            f"👁️ Selecting {SYMBOL}"
        )

        if not mt5.symbol_select(
            SYMBOL,
            True
        ):

            print(
                "❌ Could not select symbol"
            )

            return False

    print(
        f"✅ Symbol ready: {SYMBOL}"
    )

    return True


# =========================================================
# CURRENT TICK
# =========================================================

def get_tick():

    tick = mt5.symbol_info_tick(
        SYMBOL
    )

    if tick is None:

        print(
            "❌ Could not get tick"
        )

        return None

    return tick


# =========================================================
# GET BOT POSITIONS
# =========================================================

def get_bot_positions():

    positions = mt5.positions_get(
        symbol=SYMBOL
    )

    if positions is None:

        return []

    result = []

    for position in positions:

        if (
            position.magic
            == MAGIC
        ):

            result.append(
                position
            )

    return result


# =========================================================
# OPEN BUY
# =========================================================

def open_buy(
    sl,
    tp
):

    tick = get_tick()

    if tick is None:

        return False

    price = tick.ask

    print()
    print(
        "🟢 Preparing BUY"
    )

    print(
        f"Symbol: {SYMBOL}"
    )

    print(
        f"Volume: {LOT}"
    )

    print(
        f"Entry: {price}"
    )

    print(
        f"SL: {sl}"
    )

    print(
        f"TP: {tp}"
    )

    request = {

        "action":
        mt5.TRADE_ACTION_DEAL,

        "symbol":
        SYMBOL,

        "volume":
        LOT,

        "type":
        mt5.ORDER_TYPE_BUY,

        "price":
        price,

        "sl":
        float(sl),

        "tp":
        float(tp),

        "deviation":
        DEVIATION,

        "magic":
        MAGIC,

        "comment":
        "AymanScalp BUY",

        "type_time":
        mt5.ORDER_TIME_GTC,

        "type_filling":
        mt5.ORDER_FILLING_RETURN

    }

    return send_order(
        request
    )


# =========================================================
# OPEN SELL
# =========================================================

def open_sell(
    sl,
    tp
):

    tick = get_tick()

    if tick is None:

        return False

    price = tick.bid

    print()
    print(
        "🔴 Preparing SELL"
    )

    print(
        f"Symbol: {SYMBOL}"
    )

    print(
        f"Volume: {LOT}"
    )

    print(
        f"Entry: {price}"
    )

    print(
        f"SL: {sl}"
    )

    print(
        f"TP: {tp}"
    )

    request = {

        "action":
        mt5.TRADE_ACTION_DEAL,

        "symbol":
        SYMBOL,

        "volume":
        LOT,

        "type":
        mt5.ORDER_TYPE_SELL,

        "price":
        price,

        "sl":
        float(sl),

        "tp":
        float(tp),

        "deviation":
        DEVIATION,

        "magic":
        MAGIC,

        "comment":
        "AymanScalp SELL",

        "type_time":
        mt5.ORDER_TIME_GTC,

        "type_filling":
        mt5.ORDER_FILLING_RETURN

    }

    return send_order(
        request
    )


# =========================================================
# SEND ORDER
# =========================================================

def send_order(
    request
):

    print()
    print(
        "🔎 Checking trade..."
    )

    check = mt5.order_check(
        request
    )

    if check is None:

        print(
            "❌ order_check returned None"
        )

        print(
            mt5.last_error()
        )

        return False

    print(
        f"🔎 Check retcode: "
        f"{check.retcode}"
    )

    if (
        check.retcode
        != 0
    ):

        print(
            "❌ Trade check failed"
        )

        print(
            check
        )

        return False

    print(
        "✅ Trade check passed"
    )

    print(
        "🚀 Sending order..."
    )

    result = mt5.order_send(
        request
    )

    if result is None:

        print(
            "❌ order_send returned None"
        )

        print(
            mt5.last_error()
        )

        return False

    print(
        f"📡 MT5 retcode: "
        f"{result.retcode}"
    )

    if (
        result.retcode
        != mt5.TRADE_RETCODE_DONE
    ):

        print(
            "❌ Order was not executed"
        )

        print(
            result
        )

        return False

    print()
    print(
        "✅ TRADE EXECUTED"
    )

    print(
        f"🎫 Deal: "
        f"{result.deal}"
    )

    print(
        f"📄 Order: "
        f"{result.order}"
    )

    print(
        f"💰 Price: "
        f"{result.price}"
    )

    return True


# =========================================================
# CLOSE POSITION
# =========================================================

def close_position(
    position
):

    tick = get_tick()

    if tick is None:

        return False

    if (
        position.type
        == mt5.POSITION_TYPE_BUY
    ):

        close_type = (
            mt5.ORDER_TYPE_SELL
        )

        price = tick.bid

    else:

        close_type = (
            mt5.ORDER_TYPE_BUY
        )

        price = tick.ask

    print()
    print(
        f"🔄 Closing position "
        f"#{position.ticket}"
    )

    request = {

        "action":
        mt5.TRADE_ACTION_DEAL,

        "symbol":
        position.symbol,

        "volume":
        position.volume,

        "type":
        close_type,

        "position":
        position.ticket,

        "price":
        price,

        "deviation":
        DEVIATION,

        "magic":
        MAGIC,

        "comment":
        "AymanScalp CLOSE",

        "type_time":
        mt5.ORDER_TIME_GTC,

        "type_filling":
        mt5.ORDER_FILLING_RETURN

    }

    return send_order(
        request
    )


# =========================================================
# CLOSE ALL BOT POSITIONS
# =========================================================

def close_all_bot_positions():

    positions = (
        get_bot_positions()
    )

    if not positions:

        print(
            "ℹ️ No bot positions"
        )

        return True

    success = True

    for position in positions:

        result = close_position(
            position
        )

        if not result:

            success = False

    return success


# =========================================================
# SHUTDOWN
# =========================================================

def shutdown():

    try:

        mt5.shutdown()

        print(
            "🔌 MT5 disconnected"
        )

    except Exception:

        pass
