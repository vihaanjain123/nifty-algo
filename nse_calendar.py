"""
NSE trading calendar: trading days, market hours and the hourly candle grid.

NSE trades 09:15-15:30 IST, Monday to Friday, except exchange holidays (data/nse_holidays.csv).
Yahoo Finance's hourly NIFTY candles start at 09:15, 10:15, ... 15:15. The last one is only
15 minutes long (15:15-15:30), so it "closes" at 15:30, not 16:15.

The holiday file is only a convenience: if a weekday that is not on the list has no candles at
all, the forward-test engine simply finds nothing new to process and logs a skip. So a missing
holiday can never cause a trade; it can only make verify_log.py report a gap you can explain.
"""

import csv
import os
from datetime import date, time

import pandas as pd

IST = "Asia/Kolkata"
OPEN = time(9, 15)
CLOSE = time(15, 30)
BAR_STARTS = [time(h, 15) for h in range(9, 16)]  # 09:15 ... 15:15
HOLIDAY_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "nse_holidays.csv")


def _load_holidays(path=HOLIDAY_FILE):
    out = {}
    try:
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                out[date.fromisoformat(row["date"].strip())] = row["name"].strip()
    except FileNotFoundError:
        pass
    return out


HOLIDAYS = _load_holidays()


def to_ist(ts):
    ts = pd.Timestamp(ts)
    return ts.tz_localize(IST) if ts.tzinfo is None else ts.tz_convert(IST)


def now_ist():
    return pd.Timestamp.now(tz=IST)


def holiday_name(d):
    return HOLIDAYS.get(pd.Timestamp(d).date())


def is_trading_day(d):
    d = pd.Timestamp(d).date()
    return d.weekday() < 5 and d not in HOLIDAYS


def market_is_open(now=None):
    """True during 09:15-15:30 IST on an NSE trading day."""
    now = to_ist(now) if now is not None else now_ist()
    return is_trading_day(now) and OPEN <= now.time() <= CLOSE


def bar_close(start):
    """When the hourly candle that starts at `start` is complete."""
    start = to_ist(start)
    return min(start + pd.Timedelta(hours=1), start.normalize() + pd.Timedelta(hours=15, minutes=30))


def bars_on(d):
    """The expected candle start times on day `d` (empty on a holiday or weekend)."""
    if not is_trading_day(d):
        return []
    day = to_ist(pd.Timestamp(pd.Timestamp(d).date()))
    return [day + pd.Timedelta(hours=t.hour, minutes=t.minute) for t in BAR_STARTS]


def expected_bars(start, end):
    """Every expected candle start in [start, end] (both IST timestamps)."""
    start, end = to_ist(start), to_ist(end)
    out = []
    for d in pd.date_range(start.normalize(), end.normalize(), freq="D"):
        out += [b for b in bars_on(d) if start <= b <= end]
    return out


def last_closed_bar(now):
    """Start time of the most recent candle that has fully closed at `now`, or None."""
    now = to_ist(now)
    for d in pd.date_range(now.normalize() - pd.Timedelta(days=15), now.normalize(), freq="D")[::-1]:
        for b in reversed(bars_on(d)):
            if bar_close(b) <= now:
                return b
    return None


def previous_bar(b):
    """The expected candle immediately before candle `b`."""
    b = to_ist(b)
    same_day = [x for x in bars_on(b) if x < b]
    if same_day:
        return same_day[-1]
    for k in range(1, 15):
        prev = bars_on(b.normalize() - pd.Timedelta(days=k))
        if prev:
            return prev[-1]
    return None
