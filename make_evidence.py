"""
Builds a monthly evidence pack from the forward-test record, for the report and exhibition.

    python make_evidence.py                 # the current month
    python make_evidence.py --month 2027-01
    python make_evidence.py --all           # every month since the start, plus "to date"

Writes evidence/YYYY-MM/:
    equity_vs_buyhold.png   equity curve vs NIFTY buy-and-hold (same start, same capital)
    trades.csv              the month's completed trades, exactly as recorded
    stats.json              the month's and the to-date statistics
    summary.md              a short, neutral written summary

Reads the record through record.py (the same files the website shows). Needs matplotlib
(pip install -r requirements-tools.txt). Statistics are reported neutrally - nothing here
calls a result good or bad.
"""

import argparse
import json
import os

import pandas as pd

import forward_engine as fe
import nse_calendar as cal
import record
import strategy_config as cfg

ROOT = os.path.dirname(os.path.abspath(__file__))
EVIDENCE_DIR = os.path.join(ROOT, "evidence")


def _fmt_money(x):
    return "n/a" if x is None else f"Rs{x:,.2f}"


def _fmt_pct(x):
    return "n/a" if x is None else f"{x:+.2f}%"


def build(month, folder=None, out_root=EVIDENCE_DIR):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    trades = record.table("trades.csv", folder)
    equity = record.table("equity_curve.csv", folder)
    signals = record.table("signals_log.csv", folder)
    st = record.state(folder)

    m_trades = trades[trades["exit_time_ist"].str.startswith(month)] if len(trades) else trades
    to_date_eq = equity[equity["bar_time_ist"].str[:7] <= month] if len(equity) else equity
    to_date_tr = trades[trades["exit_time_ist"].str[:7] <= month] if len(trades) else trades
    m_eq = equity[equity["bar_time_ist"].str.startswith(month)] if len(equity) else equity
    m_checks = signals[signals["check_time_ist"].str.startswith(month)] if len(signals) else signals

    s_all = record.stats(to_date_tr, to_date_eq)
    # month-only returns are measured from the equity at the end of the previous month
    prev = equity[equity["bar_time_ist"].str[:7] < month] if len(equity) else equity
    base_eq = float(prev["equity_inr"].iloc[-1]) if len(prev) else cfg.STARTING_CAPITAL
    base_bh = float(prev["buy_hold_inr"].iloc[-1]) if len(prev) else cfg.STARTING_CAPITAL
    s_month = record.stats(m_trades, m_eq)
    if len(m_eq):
        s_month["total_return"] = round((float(m_eq["equity_inr"].iloc[-1]) / base_eq - 1) * 100, 2)
        s_month["buy_hold_return"] = round((float(m_eq["buy_hold_inr"].iloc[-1]) / base_bh - 1) * 100, 2)

    out = os.path.join(out_root, month)
    os.makedirs(out, exist_ok=True)

    # chart: the whole record up to the end of this month, month shaded
    fig, ax = plt.subplots(figsize=(10, 4.8), dpi=130)
    if len(to_date_eq):
        x = pd.to_datetime(to_date_eq["bar_time_ist"])
        ax.plot(range(len(x)), to_date_eq["equity_inr"].astype(float), color="#1f5fbf", lw=1.8,
                label=f"Strategy v{cfg.VERSION} (paper)")
        ax.plot(range(len(x)), to_date_eq["buy_hold_inr"].astype(float), color="#888888", lw=1.4, ls="--",
                label="NIFTY 50 buy-and-hold")
        in_month = [i for i, t in enumerate(to_date_eq["bar_time_ist"]) if t.startswith(month)]
        if in_month:
            ax.axvspan(in_month[0], in_month[-1], color="#1f5fbf", alpha=0.06, label=f"{month}")
        ticks = list(range(0, len(x), max(1, len(x) // 8)))
        ax.set_xticks(ticks, [x.iloc[i].strftime("%d %b") for i in ticks])
        for _, t in to_date_tr.iterrows():
            if t["exit_time_ist"] in set(to_date_eq["bar_time_ist"]):
                i = list(to_date_eq["bar_time_ist"]).index(t["exit_time_ist"])
                ax.plot(i, float(to_date_eq["equity_inr"].iloc[i]), "o", ms=4,
                        color="#2e7d32" if float(t["pnl_inr"]) > 0 else "#c62828")
    else:
        ax.text(0.5, 0.5, "No candles recorded yet", ha="center", va="center", transform=ax.transAxes)
    ax.axhline(cfg.STARTING_CAPITAL, color="#bbbbbb", lw=0.8)
    ax.set_ylabel("Portfolio value (Rs)")
    ax.set_title(f"NiftyAlgo forward paper test v{cfg.VERSION} - started {st.get('forward_start', cfg.FORWARD_START)} "
                 f"- to end of {month}", fontsize=10)
    ax.legend(loc="best", fontsize=8, frameon=False)
    ax.grid(alpha=0.2)
    fig.tight_layout()
    fig.savefig(os.path.join(out, "equity_vs_buyhold.png"))
    plt.close(fig)

    m_trades.to_csv(os.path.join(out, "trades.csv"), index=False)
    with open(os.path.join(out, "stats.json"), "w") as f:
        json.dump({"strategy_version": cfg.VERSION, "month": month, "month_stats": s_month,
                   "to_date_stats": s_all, "checks_logged_this_month": int(len(m_checks)),
                   "skipped_checks_this_month": int((m_checks["status"] == "SKIPPED").sum()) if len(m_checks) else 0,
                   "generated_ist": cal.now_ist().strftime("%Y-%m-%d %H:%M")}, f, indent=2)

    def stat_lines(s):
        return [f"| Completed trades | {s['trades']} ({s['wins']} with a gain, {s['losses']} with a loss or zero) |",
                f"| Win rate | {'n/a' if s['win_rate'] is None else str(s['win_rate']) + '%'} |",
                f"| Average gain / average loss | {_fmt_money(s['avg_win'])} / {_fmt_money(s['avg_loss'])} |",
                f"| Profit factor | {'n/a' if s['profit_factor'] is None else s['profit_factor']} |",
                f"| Strategy return | {_fmt_pct(s['total_return'])} |",
                f"| NIFTY buy-and-hold return | {_fmt_pct(s['buy_hold_return'])} |",
                f"| Max drawdown (strategy / buy-and-hold) | {_fmt_pct(s['max_drawdown'])} / {_fmt_pct(s['buy_hold_max_drawdown'])} |",
                f"| Fees paid | {_fmt_money(s['fees'])} |"]

    rows = ["| Trade | Direction | Entry (IST) | Exit (IST) | Exit reason | P&L |", "|---|---|---|---|---|---|"]
    rows += [f"| #{t['trade_id']} | {t['direction']} | {t['entry_time_ist']} @ {float(t['entry_price']):,.2f} | "
             f"{t['exit_time_ist']} @ {float(t['exit_price']):,.2f} | {t['exit_reason']} | "
             f"Rs{float(t['pnl_inr']):,.2f} ({float(t['pnl_pct']):+.2f}%) |" for _, t in m_trades.iterrows()]
    md = [f"# NiftyAlgo forward paper test - {month}", "",
          f"Strategy **v{cfg.VERSION}** (frozen {cfg.FROZEN_DATE}, git tag `strategy-v{cfg.VERSION}-frozen`). "
          f"Forward test started **{st.get('forward_start', cfg.FORWARD_START)}** with Rs{cfg.STARTING_CAPITAL:,.0f} "
          "of paper money. Every check is committed to GitHub by an automated workflow; trades are append-only.",
          "", f"Hourly checks logged this month: {len(m_checks)} "
              f"({int((m_checks['status'] == 'SKIPPED').sum()) if len(m_checks) else 0} skipped, each with a reason).", "",
          "![Equity vs buy-and-hold](equity_vs_buyhold.png)", "",
          f"## This month", "", "| Measure | Value |", "|---|---|", *stat_lines(s_month), "",
          "## Since the start", "", "| Measure | Value |", "|---|---|", *stat_lines(s_all), ""]
    if s_all["too_few"]:
        md += [f"> **Too few trades to draw conclusions.** {s_all['trades']} completed trade(s) so far; at least "
               "30 are needed before win rate or profit factor say much about the strategy.", ""]
    md += ["## Trades closed this month", ""] + (rows if len(m_trades) else ["No trades closed this month."])
    md += ["", "Paper trading for education only. No real money was used. Not financial advice.",
           "Check the record yourself with `python verify_log.py`."]
    with open(os.path.join(out, "summary.md"), "w") as f:
        f.write("\n".join(md) + "\n")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", help="YYYY-MM (default: this month)")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--dir", help="record folder (default: the forward record via record.py)")
    args = ap.parse_args(argv)
    folder = os.path.abspath(args.dir) if args.dir else None
    if args.all:
        eq = record.table("equity_curve.csv", folder)
        months = sorted({t[:7] for t in eq["bar_time_ist"]}) or [cal.now_ist().strftime("%Y-%m")]
    else:
        months = [args.month or cal.now_ist().strftime("%Y-%m")]
    for m in months:
        print("Wrote", os.path.relpath(build(m, folder), ROOT))


if __name__ == "__main__":
    main()
