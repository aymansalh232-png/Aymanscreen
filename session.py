import json
import subprocess
import sys
import time
from pathlib import Path
from datetime import datetime

import ai_analyzer
from telegram_sender import send_telegram, format_signal


# =========================================================
# SESSION SETTINGS
# =========================================================

SESSION_HOURS = 6

SESSION_SECONDS = SESSION_HOURS * 60 * 60

ANALYSIS_INTERVAL_MINUTES = 10

ANALYSIS_INTERVAL_SECONDS = (
    ANALYSIS_INTERVAL_MINUTES * 60
)

STATE_FILE = Path("session_state.json")


# =========================================================
# STATE
# =========================================================

def load_state():

    if not STATE_FILE.exists():
        return {
            "last_signal_key": None
        }

    try:

        return json.loads(
            STATE_FILE.read_text(
                encoding="utf-8"
            )
        )

    except Exception:

        return {
            "last_signal_key": None
        }


def save_state(state):

    STATE_FILE.write_text(
        json.dumps(
            state,
            indent=2,
            ensure_ascii=False
        ),
        encoding="utf-8"
    )


def signal_key(data):

    return "|".join([
        str(data.get("decision")),
        str(data.get("entry")),
        str(data.get("sl")),
        str(data.get("tp1")),
        str(data.get("tp2")),
        str(data.get("what_to_wait_for")),
        str(data.get("invalidation")),
    ])


# =========================================================
# CAPTURE
# =========================================================

def capture_charts():

    print("")
    print("=" * 60)
    print("STARTING CHART CAPTURE")
    print("=" * 60)

    result = subprocess.run(
        [
            sys.executable,
            "snapshot.py"
        ],
        check=False
    )

    if result.returncode != 0:

        raise RuntimeError(
            f"snapshot.py failed with exit code "
            f"{result.returncode}"
        )


# =========================================================
# ONE ANALYSIS CYCLE
# =========================================================

def run_cycle(state):

    cycle_start = time.time()

    print("")
    print("=" * 60)
    print("STARTING NEW ANALYSIS CYCLE")
    print(
        datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    )
    print("=" * 60)

    capture_charts()

    result = ai_analyzer.analyze_charts()

    key = signal_key(result)

    previous = state.get(
        "last_signal_key"
    )

    if key != previous:

        print("")
        print(
            "Signal changed -> sending Telegram"
        )

        message = format_signal(
            result
        )

        send_telegram(message)

        state["last_signal_key"] = key

        save_state(state)

    else:

        print("")
        print(
            "Signal unchanged -> "
            "Telegram message skipped"
        )

    elapsed = time.time() - cycle_start

    print("")
    print(
        f"Cycle completed in "
        f"{elapsed:.1f} seconds"
    )

    return elapsed


# =========================================================
# SESSION
# =========================================================

def main():

    session_start = time.time()

    session_end = (
        session_start +
        SESSION_SECONDS
    )

    state = load_state()

    print("")
    print("=" * 60)
    print("AYMANSCREEN 6-HOUR SESSION")
    print("=" * 60)

    print(
        f"Session length: {SESSION_HOURS} hours"
    )

    print(
        f"Analysis interval: "
        f"{ANALYSIS_INTERVAL_MINUTES} minutes"
    )

    print(
        f"Model: "
        f"{ai_analyzer.MODEL_NAME}"
    )

    print(
        "Telegram: ENABLED"
    )

    print(
        "Automatic trading: DISABLED"
    )

    print("=" * 60)

    try:

        # Send session-start notification
        send_telegram(
            "🟦 AYMANSCREEN SESSION STARTED\n\n"
            "Pair: EUR/USD\n"
            "Duration: 6 hours\n"
            "Analysis interval: 10 minutes\n"
            "Automatic trading: OFF"
        )

    except Exception as error:

        print(
            f"Telegram startup notification failed: "
            f"{error}"
        )

    cycle_number = 0

    while time.time() < session_end:

        cycle_number += 1

        print("")
        print(
            f"SESSION CYCLE #{cycle_number}"
        )

        try:

            elapsed = run_cycle(
                state
            )

        except Exception as error:

            print("")
            print("=" * 60)
            print("CYCLE ERROR")
            print("=" * 60)

            print(error)

            try:

                send_telegram(
                    "⚠️ AYMANSCREEN ERROR\n\n"
                    f"{str(error)[:1000]}"
                )

            except Exception as telegram_error:

                print(
                    f"Telegram error notification "
                    f"failed: {telegram_error}"
                )

            elapsed = 0

        remaining = (
            session_end -
            time.time()
        )

        if remaining <= 0:
            break

        sleep_time = min(
            ANALYSIS_INTERVAL_SECONDS,
            remaining
        )

        print("")
        print(
            f"Waiting {sleep_time / 60:.1f} "
            f"minutes until next analysis..."
        )

        time.sleep(
            sleep_time
        )

    print("")
    print("=" * 60)
    print("6-HOUR SESSION FINISHED")
    print("=" * 60)

    try:

        send_telegram(
            "⬛ AYMANSCREEN SESSION FINISHED\n\n"
            "6-hour analysis session completed.\n"
            "Automatic trading: OFF"
        )

    except Exception as error:

        print(
            f"Telegram finish notification "
            f"failed: {error}"
        )


if __name__ == "__main__":
    main()
