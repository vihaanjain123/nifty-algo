"""
Independent watchdog (run by .github/workflows/watchdog.yml, separate from the hourly check).

During NSE hours, if the forward record has had no successful check for 3 or more market
hours, email an alert. Exit code 0 = fine (or market closed), 2 = alert raised.
"""

import sys

import forward_engine as fe
import notify
import nse_calendar as cal
import strategy_config as cfg


def main():
    now = cal.now_ist()
    if not cal.market_is_open(now) or now < cal.to_ist(cfg.FORWARD_START + " 12:30"):
        print("Market closed or forward test not started - nothing to watch")
        return 0
    missed = fe.hours_since_success(fe.FORWARD_DIR, now)
    st = fe.load_state(fe.FORWARD_DIR)
    if missed is not None and missed < fe.ALERT_GAP_HOURS:
        print(f"OK - last successful check {st['last_success_ist']} IST")
        return 0
    msg = (f"No successful forward-test check for {missed if missed is not None else 'any'} market hours.\n"
           f"Last success: {st['last_success_ist'] or 'never'} IST. Now: {now.strftime('%Y-%m-%d %H:%M')} IST.\n"
           "Open the repository's Actions tab and look at the 'Forward test - hourly check' runs.")
    print("ALERT:", msg)
    notify.send(f"NiftyAlgo v{cfg.VERSION}: hourly checks have stopped", msg)
    return 2


if __name__ == "__main__":
    sys.exit(main())
