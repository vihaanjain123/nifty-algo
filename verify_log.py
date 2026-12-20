"""
Audits the forward-test record and prints a PASS/FAIL report.

    python verify_log.py                         # the forward record, data/forward/v1.0/
    python verify_log.py --dir data/dry_run/v1.0 --no-git

Checks
  1. Files and headers are exactly as the engine writes them.
  2. No gaps: every expected hourly candle since the start has a signals_log row.
  3. No duplicates: no candle checked twice, no trade id used twice.
  4. Append-only: every earlier committed version of each CSV is an exact prefix of the
     current file (compared against git history), so no past row was edited or deleted.
  5. Rules, recomputed from the record itself for every trade:
     position size = 20% + 60% x strength/100 and inside 20-80%; capital used matches;
     entry and exit fill at the open of the candle AFTER the signal (no look-ahead);
     held at least the minimum number of bars; a trailing-stop exit really closed past its
     stop; fees and P&L add up; running capital chains from 1,00,000; trades never overlap;
     no entry during the cooldown after a stop.
"""

import argparse
import os
import subprocess
import sys

import pandas as pd

import forward_engine as fe
import nse_calendar as cal
import strategy_config as cfg

ROOT = os.path.dirname(os.path.abspath(__file__))


class Report:
    def __init__(self):
        self.rows = []

    def add(self, name, ok, detail=""):
        self.rows.append((name, ok, detail))

    def print(self):
        width = max(len(r[0]) for r in self.rows)
        for name, ok, detail in self.rows:
            mark = {True: "PASS", False: "FAIL", None: "WARN"}[ok]
            print(f"[{mark}] {name.ljust(width)}  {detail}")
        failed = [r for r in self.rows if r[1] is False]
        print("\nRESULT:", "FAIL" if failed else "PASS",
              f"({len(failed)} failed, {sum(1 for r in self.rows if r[1] is None)} warnings, "
              f"{sum(1 for r in self.rows if r[1])} passed)")
        return not failed


def _read(path):
    if not os.path.exists(path):
        return None
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _f(x):
    return float(x) if x not in ("", None) else None


def check_git_append_only(rep, folder, names):
    rel = os.path.relpath(folder, ROOT)
    try:
        subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], check=True, capture_output=True)
    except Exception:
        rep.add("append-only (git history)", None, "not a git checkout - skipped")
        return
    shallow = subprocess.run(["git", "-C", ROOT, "rev-parse", "--is-shallow-repository"],
                             capture_output=True, text=True).stdout.strip() == "true"
    for name in names:
        path = os.path.join(folder, name)
        if not os.path.exists(path):
            continue
        current = open(path, "rb").read().decode("utf-8")
        shas = subprocess.run(["git", "-C", ROOT, "log", "--format=%H", "--", f"{rel}/{name}"],
                              capture_output=True, text=True).stdout.split()
        bad = []
        for sha in shas:
            old = subprocess.run(["git", "-C", ROOT, "show", f"{sha}:{rel}/{name}"], capture_output=True)
            if old.returncode != 0:
                continue  # file deleted in that commit - caught by the next check anyway
            if not current.startswith(old.stdout.decode("utf-8")):
                bad.append(sha[:8])
        detail = f"{len(shas)} committed versions compared" + (" (shallow clone: older history not checked)" if shallow else "")
        rep.add(f"append-only: {name}", not bad, f"edited/removed rows since commit(s) {', '.join(bad)}" if bad else detail)


def verify(folder, use_git=True, now=None):
    rep = Report()
    now = cal.to_ist(now) if now is not None else cal.now_ist()
    trades = _read(os.path.join(folder, "trades.csv"))
    signals = _read(os.path.join(folder, "signals_log.csv"))
    equity = _read(os.path.join(folder, "equity_curve.csv"))
    st = fe.load_state(folder) if os.path.exists(os.path.join(folder, "state.json")) else fe.fresh_state()

    # 1. files + headers
    for name, df, cols in (("trades.csv", trades, fe.TRADE_COLS), ("signals_log.csv", signals, fe.SIGNAL_COLS),
                           ("equity_curve.csv", equity, fe.EQUITY_COLS)):
        rep.add(f"header: {name}", df is not None and list(df.columns) == cols,
                "missing file" if df is None else ("ok" if list(df.columns) == cols else "unexpected columns"))
    if trades is None or signals is None or equity is None:
        return rep
    versions = set(trades["strategy_version"]) | set(signals["strategy_version"]) | set(equity["strategy_version"])
    rep.add("one strategy version only", versions <= {cfg.VERSION}, f"found {sorted(versions) or ['none yet']}")

    # 2. gaps
    ok_rows = signals[signals["status"] == "OK"]
    checked = set(ok_rows["bar_time_ist"])
    start = st.get("forward_start") or cfg.FORWARD_START
    last = cal.to_ist(st["last_bar"]) if st.get("last_bar") else None
    if last is None:
        rep.add("no gaps in hourly checks", True, "no candles processed yet")
    else:
        expected = [b.strftime("%Y-%m-%d %H:%M") for b in cal.expected_bars(cal.to_ist(start + " 09:15"), last)]
        missing = [b for b in expected if b not in checked]
        whole_days = sorted({m[:10] for m in missing if all(x in missing for x in
                                                            [b.strftime("%Y-%m-%d %H:%M") for b in cal.bars_on(m[:10])])})
        partial = [m for m in missing if m[:10] not in whole_days]
        if whole_days and not partial:
            rep.add("no gaps in hourly checks", None,
                    f"{len(expected)} candles expected; whole days with no candles: {', '.join(whole_days)} "
                    "(probably NSE holidays missing from data/nse_holidays.csv - add them)")
        else:
            rep.add("no gaps in hourly checks", not missing,
                    f"{len(expected) - len(missing)}/{len(expected)} candles checked" +
                    (f"; missing: {', '.join(missing[:8])}{' ...' if len(missing) > 8 else ''}" if missing else ""))
        skipped = signals[signals["status"] == "SKIPPED"]
        rep.add("skipped checks are explained", all(n.startswith("SKIPPED:") for n in skipped["note"]),
                f"{len(skipped)} skipped check(s), each with a reason")

    # 3. duplicates
    dup_bars = ok_rows["bar_time_ist"][ok_rows["bar_time_ist"].duplicated()].tolist()
    rep.add("no candle checked twice", not dup_bars, ", ".join(dup_bars[:5]) or f"{len(ok_rows)} candles")
    dup_ids = trades["trade_id"][trades["trade_id"].duplicated()].tolist()
    rep.add("no duplicated trades", not dup_ids and not trades.duplicated().any(), ", ".join(dup_ids) or f"{len(trades)} trades")
    ids = [int(x) for x in trades["trade_id"]]
    rep.add("trade ids are 1, 2, 3, ...", ids == list(range(1, len(ids) + 1)), str(ids[:10]) if ids else "none yet")
    eq_dups = equity["bar_time_ist"][equity["bar_time_ist"].duplicated()].tolist()
    rep.add("equity curve has one row per candle", not eq_dups and set(equity["bar_time_ist"]) == checked,
            f"{len(equity)} rows")

    # 4. append-only
    if use_git:
        check_git_append_only(rep, folder, ("trades.csv", "signals_log.csv", "equity_curve.csv", "heartbeat.log"))

    # 5. rules
    by_bar = ok_rows.drop_duplicates("bar_time_ist").set_index("bar_time_ist")
    problems = []
    capital = cfg.STARTING_CAPITAL
    prev_exit = None
    last_stop_signal = None
    for _, t in trades.iterrows():
        tid = t["trade_id"]
        size, strength = _f(t["position_size_pct"]), _f(t["strength"])
        if not (cfg.MIN_ALLOC <= size <= cfg.MAX_ALLOC):
            problems.append(f"#{tid} size {size}% outside {cfg.MIN_ALLOC:g}-{cfg.MAX_ALLOC:g}%")
        if abs(size - fe.allocation_pct(strength)) > 0.05:
            problems.append(f"#{tid} size {size}% != 20+60x{strength:g}/100")
        if abs(_f(t["capital_used_inr"]) - round(capital * size / 100, 2)) > 0.05:
            problems.append(f"#{tid} capital used does not match {size}% of Rs{capital:,.2f}")
        for sig, fill, what in (("signal_time_ist", "entry_time_ist", "entry"), ("exit_signal_time_ist", "exit_time_ist", "exit")):
            nxt = cal.expected_bars(cal.to_ist(t[sig]) + pd.Timedelta(minutes=1), cal.to_ist(t[sig]) + pd.Timedelta(days=10))
            if not nxt or nxt[0].strftime("%Y-%m-%d %H:%M") != t[fill]:
                problems.append(f"#{tid} {what} at {t[fill]} is not the candle right after its signal {t[sig]}")
        for fill, price, what in (("entry_time_ist", "entry_price", "entry"), ("exit_time_ist", "exit_price", "exit")):
            if t[fill] in by_bar.index and abs(_f(by_bar.loc[t[fill], "open"]) - _f(t[price])) > 0.011:
                problems.append(f"#{tid} {what} price {t[price]} != open of {t[fill]} ({by_bar.loc[t[fill], 'open']})")
        if int(t["bars_held"]) < cfg.MIN_HOLD_BARS:
            problems.append(f"#{tid} held {t['bars_held']} bars, minimum is {cfg.MIN_HOLD_BARS}")
        if t["exit_reason"] == "TRAILING STOP":
            c = by_bar.loc[t["exit_signal_time_ist"], "close"] if t["exit_signal_time_ist"] in by_bar.index else None
            stop = _f(t["stop_level_at_exit"])
            if c is not None:
                beyond = _f(c) < stop if t["direction"] == "LONG" else _f(c) > stop
                if not beyond:
                    problems.append(f"#{tid} trailing-stop exit but the close {c} was not beyond the stop {stop}")
        elif not t["exit_reason"].startswith("SIGNAL"):
            problems.append(f"#{tid} unknown exit reason {t['exit_reason']}")
        fees = round(_f(t["capital_used_inr"]) * cfg.COST_PER_SIDE * 2, 2)
        if abs(_f(t["fees_inr"]) - fees) > 0.011:
            problems.append(f"#{tid} fees {t['fees_inr']} != {fees}")
        move = (_f(t["exit_price"]) - _f(t["entry_price"])) * (1 if t["direction"] == "LONG" else -1)
        pnl = round(move * _f(t["units"]) - fees, 2)
        if abs(_f(t["pnl_inr"]) - pnl) > 0.02:
            problems.append(f"#{tid} P&L {t['pnl_inr']} != recomputed {pnl}")
        capital = round(capital + _f(t["pnl_inr"]), 2)
        if abs(_f(t["running_capital_inr"]) - capital) > 0.02:
            problems.append(f"#{tid} running capital {t['running_capital_inr']} != {capital:,.2f}")
        if prev_exit and t["entry_time_ist"] < prev_exit:
            problems.append(f"#{tid} entered at {t['entry_time_ist']} before the previous trade closed ({prev_exit})")
        if last_stop_signal:
            gap = len(cal.expected_bars(cal.to_ist(last_stop_signal) + pd.Timedelta(minutes=1), cal.to_ist(t["signal_time_ist"])))
            if gap < cfg.COOLDOWN_BARS:
                problems.append(f"#{tid} signal {gap} bars after a stop, cooldown is {cfg.COOLDOWN_BARS}")
        prev_exit = t["exit_time_ist"]
        last_stop_signal = t["exit_signal_time_ist"] if t["exit_reason"] == "TRAILING STOP" else None
    rep.add("trading rules followed on every trade", not problems,
            "; ".join(problems[:6]) + (" ..." if len(problems) > 6 else "") if problems else f"{len(trades)} trades recomputed")
    if len(trades):
        rep.add("final capital matches state.json", abs(capital - float(st.get("capital", capital))) < 0.02 or st.get("capital") is None,
                f"Rs{capital:,.2f}")
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=fe.FORWARD_DIR)
    ap.add_argument("--no-git", action="store_true")
    args = ap.parse_args(argv)
    folder = os.path.abspath(args.dir)
    print(f"Verifying {os.path.relpath(folder, ROOT)} (strategy v{cfg.VERSION})\n")
    return 0 if verify(folder, use_git=not args.no_git).print() else 1


if __name__ == "__main__":
    sys.exit(main())
