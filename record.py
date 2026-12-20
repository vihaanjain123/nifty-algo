"""
Reads the forward-test record (data/forward/v1.0/) and computes its statistics.

Every place that SHOWS the record - the Render site, the local app, make_evidence.py - reads
it through here, from the same files in the GitHub repo, so they always show identical trades:

  NIFTYALGO_RECORD_SOURCE=auto    (default) the repo's raw GitHub files, falling back to the
                                  local copy if GitHub can't be reached
  NIFTYALGO_RECORD_SOURCE=remote  only GitHub
  NIFTYALGO_RECORD_SOURCE=local   only the local checkout (e.g. after `git pull`)

Nothing here ever writes to the record.
"""

import io
import json
import os
import threading
import time
import urllib.request

import pandas as pd

import forward_engine as fe
import nse_calendar as cal
import strategy_config as cfg

REPO = os.environ.get("NIFTYALGO_REPO", "vihaanjain123/nifty-algo")
BRANCH = os.environ.get("NIFTYALGO_BRANCH", "main")
REMOTE = os.environ.get("NIFTYALGO_RECORD_URL",
                        f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/data/forward/v{cfg.VERSION}")
SOURCE = os.environ.get("NIFTYALGO_RECORD_SOURCE", "auto").lower()
LOCAL_DIR = os.environ.get("NIFTYALGO_RECORD_DIR", fe.FORWARD_DIR)
CACHE_SECONDS = 120
FILES = ("trades.csv", "signals_log.csv", "equity_curve.csv", "state.json", "heartbeat.log")

_cache = {}
_lock = threading.Lock()


def _fetch_remote(name):
    req = urllib.request.Request(f"{REMOTE}/{name}?t={int(time.time() // CACHE_SECONDS)}",
                                 headers={"User-Agent": "NiftyAlgo", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(req, timeout=6) as r:
        return r.read().decode("utf-8")


def _read_local(name, folder=None):
    with open(os.path.join(folder or LOCAL_DIR, name), encoding="utf-8") as f:
        return f.read()


def raw_text(name, folder=None):
    """(text or None, where it came from)."""
    if folder:
        try:
            return _read_local(name, folder), "local"
        except FileNotFoundError:
            return None, "missing"
    with _lock:
        hit = _cache.get(name)
        if hit and time.time() - hit[0] < CACHE_SECONDS:
            return hit[1], hit[2]
    text, where = None, "missing"
    if SOURCE in ("auto", "remote"):
        try:
            text, where = _fetch_remote(name), "GitHub"
        except Exception:
            text = None
    if text is None and SOURCE in ("auto", "local"):
        try:
            text, where = _read_local(name), "local copy"
        except FileNotFoundError:
            pass
    with _lock:
        _cache[name] = (time.time(), text, where)
    return text, where


def table(name, folder=None):
    cols = {"trades.csv": fe.TRADE_COLS, "signals_log.csv": fe.SIGNAL_COLS, "equity_curve.csv": fe.EQUITY_COLS}[name]
    text, _ = raw_text(name, folder)
    if not text or not text.strip():
        return pd.DataFrame(columns=cols)
    return pd.read_csv(io.StringIO(text), dtype=str, keep_default_na=False)


def state(folder=None):
    text, _ = raw_text("state.json", folder)
    try:
        return json.loads(text) if text else fe.fresh_state()
    except ValueError:
        return fe.fresh_state()


def heartbeat_lines(folder=None, n=20):
    text, _ = raw_text("heartbeat.log", folder)
    return [l for l in (text or "").splitlines() if l.strip()][-n:]


def _num(df, col):
    return pd.to_numeric(df[col], errors="coerce") if col in df else pd.Series(dtype=float)


def stats(trades, equity):
    """Neutral statistics from real recorded trades only. Values are None when undefined."""
    pnl = _num(trades, "pnl_inr").dropna()
    wins, losses = pnl[pnl > 0], pnl[pnl <= 0]
    eq = _num(equity, "equity_inr").dropna()
    bh = _num(equity, "buy_hold_inr").dropna()
    start = cfg.STARTING_CAPITAL
    dd = None
    if len(eq):
        curve = pd.concat([pd.Series([start]), eq.reset_index(drop=True)])
        dd = round(float(((curve / curve.cummax()) - 1).min() * 100), 2)
    bh_dd = None
    if len(bh):
        curve = pd.concat([pd.Series([start]), bh.reset_index(drop=True)])
        bh_dd = round(float(((curve / curve.cummax()) - 1).min() * 100), 2)
    return {
        "trades": int(len(pnl)), "wins": int(len(wins)), "losses": int(len(losses)),
        "win_rate": round(len(wins) / len(pnl) * 100, 1) if len(pnl) else None,
        "avg_win": round(float(wins.mean()), 2) if len(wins) else None,
        "avg_loss": round(float(losses.mean()), 2) if len(losses) else None,
        "profit_factor": round(float(wins.sum() / abs(losses.sum())), 2) if len(losses) and losses.sum() != 0 else None,
        "net_pnl": round(float(pnl.sum()), 2),
        "fees": round(float(_num(trades, "fees_inr").sum()), 2),
        "equity": round(float(eq.iloc[-1]), 2) if len(eq) else start,
        "total_return": round((float(eq.iloc[-1]) / start - 1) * 100, 2) if len(eq) else 0.0,
        "buy_hold": round(float(bh.iloc[-1]), 2) if len(bh) else start,
        "buy_hold_return": round((float(bh.iloc[-1]) / start - 1) * 100, 2) if len(bh) else 0.0,
        "max_drawdown": dd, "buy_hold_max_drawdown": bh_dd,
        "too_few": len(pnl) < 30,
    }


def health(st, now=None):
    """('ok'|'late'|'waiting', sentence) from the last successful check."""
    now = cal.to_ist(now) if now is not None else cal.now_ist()
    last = st.get("last_success_ist")
    if not last:
        start = cal.to_ist(cfg.FORWARD_START + " 09:15")
        if now < start:
            return "waiting", f"The forward test starts on {start.strftime('%d %b %Y')}."
        return "late", "No successful check has been recorded yet."
    missed = len(cal.expected_bars(cal.to_ist(last), now - pd.Timedelta(minutes=70)))
    if missed >= 2:
        return "late", f"Last successful check {last} IST - {missed} hourly checks overdue."
    return "ok", f"Last successful check {last} IST."


def why_rows(signals, times):
    """The signals_log rows for the given candle times (for the 'Why did it trade?' panel)."""
    if not len(signals) or "bar_time_ist" not in signals:
        return {}
    s = signals[signals["status"] == "OK"].drop_duplicates("bar_time_ist", keep="first").set_index("bar_time_ist")
    return {t: s.loc[t].to_dict() for t in times if t in s.index}
