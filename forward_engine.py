"""
The forward-test engine: ONE code path for every hourly check.

GitHub Actions calls `run_check()` once an hour; the dry run calls exactly the same function
with past data and a simulated clock. Nothing else ever writes the forward record.

How a check works
-----------------
1. Fetch NIFTY hourly candles (retries with backoff). Bad, empty or stale data -> a
   "SKIPPED: reason" row is logged and NOTHING else happens (no trade on bad data).
2. Every fully closed candle that has not been processed yet is processed in time order
   (so a late or missed GitHub run catches up instead of losing candles):
     a. an order decided on the previous candle fills at THIS candle's open,
     b. the strategy is evaluated on this candle's close (closed candles only),
     c. a new entry or exit decision becomes an order for the NEXT candle's open.
   If the next candle has already started, its open is known, so the order fills right away.
3. Results are APPENDED to the CSV files. Nothing already written is ever changed:
     trades.csv        one row per completed trade (written once, when the trade closes)
     signals_log.csv   one row per candle checked, plus one row per skipped check
     equity_curve.csv  equity after every candle, next to NIFTY buy-and-hold
     heartbeat.log     one line per run
   state.json holds the open position, pending order and counters (it is the only file that
   is overwritten, and it is rebuilt from nothing but the rules and the candles).

Strategy rules come only from strategy_config.json (v1.0, frozen).
"""

import csv
import json
import os
import time
from datetime import datetime, timedelta, timezone

import pandas as pd

import algo_core as core
import nse_calendar as cal
import strategy_config as cfg

ROOT = os.path.dirname(os.path.abspath(__file__))
FORWARD_DIR = os.path.join(ROOT, "data", "forward", f"v{cfg.VERSION}")
DRY_RUN_DIR = os.path.join(ROOT, "data", "dry_run", f"v{cfg.VERSION}")

HISTORY_DAYS = 200                 # ~900 hourly candles: plenty for the 400-bar average
MIN_BARS = cfg.MA_SLOW + 25        # less than this and the indicators are not trustworthy
ALERT_GAP_HOURS = 3

TRADE_COLS = [
    "trade_id", "strategy_version", "record_type", "direction",
    "signal_time_ist", "entry_time_ist", "entry_price", "strength", "position_size_pct",
    "capital_used_inr", "units", "initial_stop", "stop_level_at_exit",
    "exit_signal_time_ist", "exit_time_ist", "exit_price", "exit_reason", "bars_held",
    "fees_inr", "pnl_inr", "pnl_pct", "running_capital_inr",
]
SIGNAL_COLS = [
    "check_time_ist", "bar_time_ist", "status", "note", "strategy_version", "record_type",
    "open", "high", "low", "close", "ma20", "ma100", "ma400", "rsi", "adx", "atr10",
    "ma_separation_pct", "ma20_crosses", "net_move_10", "pattern",
    "adx_strong", "ma_separated", "not_oscillating", "atr_justified", "swing_meaningful",
    "not_choppy", "not_recovering", "uptrend", "downtrend", "ma20_above_ma100", "ma20_below_ma100",
    "close_above_ma20", "close_below_ma20", "rsi_ok_long", "rsi_ok_short", "candle_ok_long", "candle_ok_short",
    "signal", "strength", "alloc_pct", "action", "position", "cooldown_left",
]
EQUITY_COLS = ["bar_time_ist", "check_time_ist", "strategy_version", "record_type", "nifty_close",
               "equity_inr", "cash_inr", "position", "buy_hold_inr"]


class BadData(Exception):
    """The data cannot be trusted for this check - log a skip, do nothing else."""


# ------------------------------------------------------------------ data
def _yf_download(start, end):
    import yfinance as yf
    return yf.download(cfg.SYMBOL, start=start, end=end, interval="1h", progress=False,
                       timeout=core.NETWORK_TIMEOUT, auto_adjust=False)


def fetch_candles(now, download=_yf_download, retries=3, sleep=time.sleep):
    """Raw hourly candles (including any candle still in progress). Retries with backoff."""
    end = (cal.to_ist(now) + pd.Timedelta(days=1)).date()
    start = end - timedelta(days=HISTORY_DAYS)
    last_err = None
    for attempt in range(retries):
        try:
            df = download(start, end)
            if df is not None and len(df):
                return df
            last_err = BadData("Yahoo Finance returned no data")
        except Exception as e:  # network error, rate limit, bad response
            last_err = e
        if attempt < retries - 1:
            sleep(2 * 2 ** attempt)   # 2s, 4s, ...
    raise BadData(f"data download failed after {retries} tries ({type(last_err).__name__}: {last_err})")


def clean_candles(df):
    """Normalise a yfinance frame: flat columns, IST index, sorted, no duplicates, sane prices."""
    if df is None or len(df) == 0:
        raise BadData("empty data")
    df = core._flatten(df.copy())
    missing = [c for c in ("Open", "High", "Low", "Close") if c not in df.columns]
    if missing:
        raise BadData(f"missing columns {missing}")
    df = df[["Open", "High", "Low", "Close"]].apply(pd.to_numeric, errors="coerce")
    idx = pd.DatetimeIndex(df.index)
    idx = idx.tz_localize("UTC") if idx.tz is None else idx
    df.index = idx.tz_convert(cal.IST)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df = df.dropna(subset=["Open", "High", "Low", "Close"])
    # keep only real NSE session candles (drops odd pre-open or after-hours stamps)
    t = df.index.time
    df = df[(t >= cal.OPEN) & (t < cal.CLOSE)]
    if len(df) == 0:
        raise BadData("no candles inside NSE hours")
    bad = (df["High"] < df["Low"]) | (df[["Open", "High", "Low", "Close"]] <= 0).any(axis=1) | \
          (df["Close"] > df["High"] * 1.0001) | (df["Close"] < df["Low"] * 0.9999)
    if bad.any():
        raise BadData(f"impossible candle at {df.index[bad.argmax()].strftime('%Y-%m-%d %H:%M')}")
    jump = df["Close"].pct_change().abs()
    if (jump > 0.10).any():   # NIFTY has not moved 10% in an hour in modern history; treat as corrupt
        raise BadData(f"price jump over 10% at {df.index[jump.argmax()].strftime('%Y-%m-%d %H:%M')}")
    return df


# ------------------------------------------------------------------ state + files
def fresh_state():
    return {"strategy_version": cfg.VERSION, "forward_start": cfg.FORWARD_START,
            "capital": cfg.STARTING_CAPITAL, "position": None, "pending": None, "cooldown": 0,
            "last_bar": None, "last_signal_side": None, "next_trade_id": 1,
            "bh_units": None, "bh_start_price": None, "checks_completed": 0, "bars_processed": 0,
            "last_success_ist": None, "last_run_ist": None, "last_gap_alert_ist": None}


def load_state(out_dir):
    try:
        with open(os.path.join(out_dir, "state.json"), encoding="utf-8") as f:
            st = json.load(f)
    except FileNotFoundError:
        return fresh_state()
    if st.get("strategy_version") != cfg.VERSION:
        raise RuntimeError(f"state.json belongs to strategy v{st.get('strategy_version')}, not v{cfg.VERSION}. "
                           "A new version must use a new record folder.")
    base = fresh_state()
    base.update(st)
    return base


def save_state(out_dir, st):
    tmp = os.path.join(out_dir, "state.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=2)
    os.replace(tmp, os.path.join(out_dir, "state.json"))


def append_rows(path, cols, rows):
    """Append-only CSV writer. Writes the header only when creating the file."""
    if not rows:
        return
    new = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        if new:
            w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in cols})


def append_line(path, line):
    with open(path, "a", encoding="utf-8") as f:
        f.write(line.rstrip("\n") + "\n")


def ensure_files(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for name, cols in (("trades.csv", TRADE_COLS), ("signals_log.csv", SIGNAL_COLS), ("equity_curve.csv", EQUITY_COLS)):
        p = os.path.join(out_dir, name)
        if not os.path.exists(p) or os.path.getsize(p) == 0:
            with open(p, "w", newline="", encoding="utf-8") as f:
                csv.writer(f, lineterminator="\n").writerow(cols)


# ------------------------------------------------------------------ the trading rules
def _fmt(ts):
    return cal.to_ist(ts).strftime("%Y-%m-%d %H:%M")


def allocation_pct(strength):
    s = max(0.0, min(100.0, float(strength or 0)))
    return round(cfg.MIN_ALLOC + (cfg.MAX_ALLOC - cfg.MIN_ALLOC) * s / 100, 1)


def stop_level(pos):
    if pos["direction"] == "LONG":
        return round(pos["extreme"] * (1 - cfg.TRAILING_STOP_PCT), 2)
    return round(pos["extreme"] * (1 + cfg.TRAILING_STOP_PCT), 2)


def fill_pending(st, bar_time, price, record_type):
    """Fill the order decided on the previous candle at this candle's open. Returns (events, trade_row)."""
    order = st["pending"]
    st["pending"] = None
    price = round(float(price), 2)
    if order["type"] == "ENTRY":
        invested = round(st["capital"] * order["alloc_pct"] / 100, 2)
        units = round(invested / price, 4)
        pos = {"trade_id": st["next_trade_id"], "direction": order["direction"], "signal_time": order["signal_time"],
               "entry_time": _fmt(bar_time), "entry_price": price, "units": units, "invested": invested,
               "strength": order["strength"], "alloc_pct": order["alloc_pct"], "extreme": price, "bars": 0}
        pos["initial_stop"] = stop_level(pos)
        st["position"] = pos
        st["next_trade_id"] += 1
        return [{"type": "ENTRY", "trade_id": pos["trade_id"], "direction": pos["direction"], "price": price,
                 "time": pos["entry_time"], "alloc_pct": pos["alloc_pct"], "invested": invested,
                 "strength": pos["strength"], "stop": pos["initial_stop"]}], None

    pos = st["position"]
    move = price - pos["entry_price"] if pos["direction"] == "LONG" else pos["entry_price"] - price
    fees = round(pos["invested"] * cfg.COST_PER_SIDE * 2, 2)
    pnl = round(move * pos["units"] - fees, 2)
    st["capital"] = round(st["capital"] + pnl, 2)
    st["position"] = None
    row = {"trade_id": pos["trade_id"], "strategy_version": cfg.VERSION, "record_type": record_type,
           "direction": pos["direction"], "signal_time_ist": pos["signal_time"], "entry_time_ist": pos["entry_time"],
           "entry_price": pos["entry_price"], "strength": pos["strength"], "position_size_pct": pos["alloc_pct"],
           "capital_used_inr": pos["invested"], "units": pos["units"], "initial_stop": pos["initial_stop"],
           "stop_level_at_exit": order["stop_level"], "exit_signal_time_ist": order["signal_time"],
           "exit_time_ist": _fmt(bar_time), "exit_price": price, "exit_reason": order["reason"],
           "bars_held": pos["bars"], "fees_inr": fees, "pnl_inr": pnl,
           "pnl_pct": round(pnl / pos["invested"] * 100, 3), "running_capital_inr": st["capital"]}
    return [{"type": "EXIT", "trade_id": pos["trade_id"], "direction": pos["direction"], "price": price,
             "time": row["exit_time_ist"], "reason": order["reason"], "pnl": pnl, "pnl_pct": row["pnl_pct"],
             "capital": st["capital"]}], row


def decide_on_close(st, bar_time, a):
    """Apply the v1.0 rules to one closed candle. May create an order for the next candle's open."""
    price = a["price"]
    if st["cooldown"] > 0:
        st["cooldown"] -= 1
    pos = st["position"]
    if pos:
        pos["bars"] += 1
        long_ = pos["direction"] == "LONG"
        pos["extreme"] = round(max(pos["extreme"], price) if long_ else min(pos["extreme"], price), 2)
        stop = stop_level(pos)
        stop_hit = price < stop if long_ else price > stop
        flipped = (not a["ma_signal"]) if long_ else (not a["ma_signal_short"])
        if pos["bars"] >= cfg.MIN_HOLD_BARS and (stop_hit or flipped):
            reason = "TRAILING STOP" if stop_hit else "SIGNAL REVERSAL (MA20 crossed back over MA100)"
            st["pending"] = {"type": "EXIT", "reason": reason, "signal_time": _fmt(bar_time), "stop_level": stop}
            if stop_hit:
                st["cooldown"] = cfg.COOLDOWN_BARS
            return f"EXIT ORDER: {reason} - fills at next candle's open"
        held = f"HOLDING {pos['direction']} (bar {pos['bars']}, stop {stop:,.2f})"
        if pos["bars"] < cfg.MIN_HOLD_BARS and (stop_hit or flipped):
            held += f" - exit condition met but minimum hold is {cfg.MIN_HOLD_BARS} bars"
        return held
    if st["pending"]:
        return "WAITING FOR FILL"
    if a["side"] in ("LONG", "SHORT"):
        if st["cooldown"] > 0:
            return f"{a['side']} SIGNAL IGNORED: cooldown after a stop ({st['cooldown']} bars left)"
        alloc = allocation_pct(a["strength"])
        st["pending"] = {"type": "ENTRY", "direction": a["side"], "strength": int(a["strength"]),
                         "alloc_pct": alloc, "signal_time": _fmt(bar_time)}
        return f"ENTRY ORDER: {a['side']} {alloc}% of capital - fills at next candle's open"
    return f"NO TRADE (cooldown {st['cooldown']} bars left)" if st["cooldown"] else "NO TRADE"


def _signal_row(check_time, bar_time, bar, a, action, st, record_type, status="OK", note=""):
    row = {"check_time_ist": _fmt(check_time), "bar_time_ist": _fmt(bar_time), "status": status, "note": note,
           "strategy_version": cfg.VERSION, "record_type": record_type,
           "open": round(float(bar["Open"]), 2), "high": round(float(bar["High"]), 2),
           "low": round(float(bar["Low"]), 2), "close": round(float(bar["Close"]), 2),
           "action": action, "cooldown_left": st["cooldown"],
           "position": st["position"]["direction"] if st["position"] else "FLAT"}
    if a:
        row.update({k: a[k] for k in ("ma20", "ma100", "ma400", "rsi", "adx", "atr10", "ma_separation_pct",
                                      "ma20_crosses", "net_move_10", "pattern", "strength", "alloc_pct")})
        row.update(a["filters"])
        row["signal"] = a["side"]
    return row


def _skip(out_dir, check_time, reason, st, record_type):
    append_rows(os.path.join(out_dir, "signals_log.csv"), SIGNAL_COLS, [{
        "check_time_ist": _fmt(check_time), "status": "SKIPPED", "note": reason,
        "strategy_version": cfg.VERSION, "record_type": record_type,
        "position": st["position"]["direction"] if st["position"] else "FLAT", "cooldown_left": st["cooldown"]}])


# ------------------------------------------------------------------ one hourly check
def run_check(now=None, out_dir=FORWARD_DIR, fetch=None, record_type="forward", forward_start=None):
    """
    Run one check. Returns a summary dict: status, headline, events (for emails), new trades.
    `fetch(now)` returns raw candles; the default downloads from Yahoo Finance with retries.
    Never raises for data problems - those become a SKIPPED row.
    """
    now = cal.to_ist(now) if now is not None else cal.now_ist()
    fetch = fetch or (lambda n: fetch_candles(n))
    forward_start = cal.to_ist(forward_start or cfg.FORWARD_START + " 09:15")
    ensure_files(out_dir)
    st = load_state(out_dir)
    if st["last_bar"] is None:
        st["forward_start"] = forward_start.strftime("%Y-%m-%d")   # the record states its own start date
    st["last_run_ist"] = _fmt(now)
    summary = {"status": "OK", "now": _fmt(now), "events": [], "trades": [], "bars": 0, "signal": None}

    def finish(status, msg):
        summary["status"], summary["headline"] = status, msg
        append_line(os.path.join(out_dir, "heartbeat.log"),
                    f"{now.strftime('%Y-%m-%d %H:%M:%S')} IST | v{cfg.VERSION} | {record_type} | {status} | {msg}")
        save_state(out_dir, st)
        return summary

    if not cal.is_trading_day(now):
        why = f"NSE holiday ({cal.holiday_name(now)})" if cal.holiday_name(now) else "weekend"
        _skip(out_dir, now, f"SKIPPED: market closed - {why}", st, record_type)
        return finish("SKIPPED", f"market closed - {why}")
    if now < forward_start:
        return finish("SKIPPED", f"before forward-test start {_fmt(forward_start)}")

    try:
        raw = clean_candles(fetch(now))
    except BadData as e:
        _skip(out_dir, now, f"SKIPPED: {e}", st, record_type)
        return finish("SKIPPED", str(e))

    raw = raw[raw.index <= now]                     # never use a candle that hasn't started yet
    closed = raw[[cal.bar_close(t) <= now for t in raw.index]]
    in_progress = raw[[cal.bar_close(t) > now for t in raw.index]]
    if len(closed) < MIN_BARS:
        _skip(out_dir, now, f"SKIPPED: only {len(closed)} closed candles, need {MIN_BARS}", st, record_type)
        return finish("SKIPPED", "not enough history")

    df = core.add_indicators(closed)
    last = cal.to_ist(st["last_bar"]) if st["last_bar"] else None
    todo = [i for i, t in enumerate(df.index) if t >= forward_start and (last is None or t > last)]

    expected = cal.last_closed_bar(now)
    if not todo:
        # Stale = the data is missing a candle that closed well before this check (Yahoo can lag
        # by a few minutes on the newest candle, so that one alone is tolerated for 20 minutes).
        behind = expected is not None and df.index[-1] < expected
        if behind and (df.index[-1] < cal.previous_bar(expected)
                       or now - cal.bar_close(expected) > pd.Timedelta(minutes=20)):
            _skip(out_dir, now, f"SKIPPED: stale data - newest candle {_fmt(df.index[-1])}, expected {_fmt(expected)}",
                  st, record_type)
            return finish("SKIPPED", f"stale data (newest candle {_fmt(df.index[-1])})")
        st["last_success_ist"] = _fmt(now)
        st["checks_completed"] += 1
        return finish("OK", "no new closed candle since the last check")

    sig_rows, eq_rows, trade_rows = [], [], []
    for i in todo:
        t, bar = df.index[i], df.iloc[i]
        note = ""
        prev = cal.previous_bar(t)
        # A hole inside a trading session (Yahoo dropped a candle). A whole missing day is treated
        # as an unlisted holiday instead, since nothing at all traded that day.
        gap = (prev is not None and i > 0 and df.index[i - 1] < prev
               and bool((df.index.normalize() == prev.normalize()).any()))
        if st["pending"]:
            ev, row = fill_pending(st, t, bar["Open"], record_type)
            summary["events"] += ev
            if row:
                trade_rows.append(row)
        if st["bh_units"] is None:
            st["bh_start_price"] = round(float(bar["Open"]), 2)
            st["bh_units"] = round(cfg.STARTING_CAPITAL * (1 - cfg.COST_PER_SIDE) / float(bar["Open"]), 6)
        a = core.analyze(df, i)
        if a is None:
            sig_rows.append(_signal_row(now, t, bar, None, "NONE", st, record_type, "SKIPPED",
                                        "SKIPPED: indicators not ready"))
        else:
            if gap:
                # A candle is missing just before this one: manage an open trade as normal, but
                # never OPEN a new trade on a window with a hole in it.
                note = f"missing candle(s) before this one (expected {_fmt(prev)}): no new entries"
                saved = a["side"]
                a = dict(a, side="HOLD")
                action = decide_on_close(st, t, a)
                a["side"] = saved
            else:
                action = decide_on_close(st, t, a)
            sig_rows.append(_signal_row(now, t, bar, a, action, st, record_type, note=note))
            if a["side"] != st["last_signal_side"]:
                if st["last_signal_side"] is not None:
                    summary["events"].append({"type": "SIGNAL", "from": st["last_signal_side"], "to": a["side"],
                                              "time": _fmt(t), "price": a["price"],
                                              "in_position": bool(st["position"] or st["pending"])})
                st["last_signal_side"] = a["side"]
            summary["signal"] = a["side"]
        close = float(bar["Close"])
        unreal = 0.0
        pos = st["position"]
        if pos:
            mv = close - pos["entry_price"] if pos["direction"] == "LONG" else pos["entry_price"] - close
            unreal = mv * pos["units"] - pos["invested"] * cfg.COST_PER_SIDE   # entry cost already paid
        eq_rows.append({"bar_time_ist": _fmt(t), "check_time_ist": _fmt(now), "strategy_version": cfg.VERSION,
                        "record_type": record_type, "nifty_close": round(close, 2),
                        "equity_inr": round(st["capital"] + unreal, 2), "cash_inr": st["capital"],
                        "position": pos["direction"] if pos else "FLAT",
                        "buy_hold_inr": round(st["bh_units"] * close, 2)})
        st["last_bar"] = t.isoformat()
        st["bars_processed"] += 1

    # The next candle has already started: its open is a known, real price, so fill now.
    if st["pending"] and len(in_progress):
        t_next = in_progress.index[0]
        if t_next > df.index[-1]:
            ev, row = fill_pending(st, t_next, in_progress.iloc[0]["Open"], record_type)
            summary["events"] += ev
            if row:
                trade_rows.append(row)

    append_rows(os.path.join(out_dir, "trades.csv"), TRADE_COLS, trade_rows)
    append_rows(os.path.join(out_dir, "signals_log.csv"), SIGNAL_COLS, sig_rows)
    append_rows(os.path.join(out_dir, "equity_curve.csv"), EQUITY_COLS, eq_rows)

    prev_ok = cal.to_ist(st["last_success_ist"]) if st["last_success_ist"] else None
    if prev_ok is not None and len(cal.expected_bars(prev_ok, now - pd.Timedelta(hours=1))) >= ALERT_GAP_HOURS:
        summary["events"].append({"type": "RECOVERED", "since": _fmt(prev_ok)})
    st["last_success_ist"] = _fmt(now)
    st["checks_completed"] += 1
    summary["bars"], summary["trades"] = len(todo), trade_rows
    pos = st["position"]
    tail = f", in {pos['direction']} trade #{pos['trade_id']}" if pos else ""
    return finish("OK", f"{len(todo)} candle(s) checked, last {_fmt(df.index[todo[-1]])}, "
                        f"signal {summary['signal']}{tail}")


# ------------------------------------------------------------------ messages
def commit_message(summary):
    sig = summary.get("signal") or summary["status"]
    extra = [e for e in summary["events"] if e["type"] in ("ENTRY", "EXIT")]
    bits = [f"{e['type'].lower()} {e['direction']} #{e['trade_id']} @ {e['price']:,.2f}" for e in extra]
    msg = f"Signal check {summary['now']} IST: {sig}"
    if summary["status"] == "SKIPPED":
        msg += f" ({summary.get('headline', '')})"
    if bits:
        msg += " - " + "; ".join(bits)
    return msg


def email_for(summary):
    """(subject, body) for events worth an email, or None."""
    lines, kinds = [], []
    for e in summary["events"]:
        if e["type"] == "ENTRY":
            kinds.append("Entry")
            lines.append(f"ENTRY #{e['trade_id']}: {e['direction']} at {e['price']:,.2f} ({e['time']} IST), "
                         f"{e['alloc_pct']}% of capital = Rs{e['invested']:,.0f}, strength {e['strength']}/100, "
                         f"initial stop {e['stop']:,.2f}")
        elif e["type"] == "EXIT":
            kinds.append("Exit")
            lines.append(f"EXIT #{e['trade_id']}: {e['direction']} closed at {e['price']:,.2f} ({e['time']} IST), "
                         f"reason: {e['reason']}, P&L Rs{e['pnl']:,.2f} ({e['pnl_pct']:+.2f}%), "
                         f"capital now Rs{e['capital']:,.2f}")
        elif e["type"] == "SIGNAL" and not e.get("in_position"):
            # While a trade is open the raw signal can flicker every hour; entries and exits are
            # emailed anyway, so only email signal changes while flat (all are still logged).
            kinds.append("Signal change")
            lines.append(f"Signal changed {e['from']} -> {e['to']} on the {e['time']} candle (close {e['price']:,.2f})")
        elif e["type"] == "RECOVERED":
            kinds.append("Recovered")
            lines.append(f"Checks resumed after a gap: the last successful check before this was {e['since']} IST.")
    if not lines:
        return None
    subject = f"NiftyAlgo v{cfg.VERSION}: " + ", ".join(dict.fromkeys(kinds))
    return subject, "\n".join(lines) + f"\n\nCheck time: {summary['now']} IST"


def hours_since_success(out_dir, now=None):
    """Trading hours (expected candles) since the last successful check - used by the watchdog."""
    now = cal.to_ist(now) if now is not None else cal.now_ist()
    st = load_state(out_dir)
    if not st["last_success_ist"]:
        return None
    return len(cal.expected_bars(cal.to_ist(st["last_success_ist"]), now - pd.Timedelta(hours=1)))


def utc_now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
