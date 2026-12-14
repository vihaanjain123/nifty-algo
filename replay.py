"""
Practice replay: step through a hidden stretch of real NIFTY hours, one bar at a time.
You trade with virtual money while the algorithm trades the same bars next to you, using
exactly the rules that power the live dashboard. The dates are hidden until the end so
you can't simply remember what the market did.

The server only ever sends bars up to the current one, so the future cannot be peeked at.

Each visitor plays their own round, kept in its own file named by a `sid` (a random id in
their browser's session cookie - see app.py), so one visitor's replay never interferes with
another's. Callers that don't pass one (direct use, tests) share a "default" round.
"""

import random

import algo_core as core
import paper_trader as pt
import storage

HISTORY_BARS = 120      # candles you can see before you start
PLAY_BARS = 84          # hourly steps in one round (about 12 trading days)


def _file(sid):
    return f"replay_{sid or 'default'}.json"


def _mask_labels(times):
    """Hide real dates: 'Day 3 11:15' instead of '12 Mar 11:15'."""
    labels, day, last = [], 0, None
    for t in times:
        d = t.strftime("%Y-%m-%d")
        if d != last:
            day += 1
            last = d
        labels.append(f"Day {day} {t.strftime('%H:%M')}")
    return labels


def new_session(sid=None):
    df, sample = core.get_data()
    n = len(df)
    lo = 420 + HISTORY_BARS
    hi = n - PLAY_BARS - 2
    if hi <= lo:
        raise ValueError("Not enough history for a replay yet.")
    start = random.randint(lo, hi)
    w0, w1 = start - HISTORY_BARS, start + PLAY_BARS
    bars = core.chart_payload(df, end_i=w1, n=w1 - w0 + 1)
    bars["x"] = _mask_labels(df.index[w0:w1 + 1])
    analyses = [core.analyze(df, i) for i in range(w0, w1 + 1)]
    state = {
        "bars": bars, "analyses": analyses, "cursor": HISTORY_BARS, "done": False, "sample": sample,
        "you": pt.fresh_state(), "algo": pt.fresh_state(), "events": [], "eq_you": [], "eq_algo": [],
        "reveal": f"{df.index[start].strftime('%d %b %Y')} to {df.index[w1].strftime('%d %b %Y')}",
        "message": "Round started. Read the chart, then trade or step forward one hour at a time.",
    }
    algo = pt.Account(state["algo"])
    _algo_act(state, algo)
    _record_equity(state)
    with storage.lock():
        storage.save_json(_file(sid), state)
    return state


def _why(event, a):
    if event["type"] == "OPEN":
        return (f"The algorithm opened a {event['direction'].lower()} because every condition passed "
                f"(signal strength {event['strength']}/100, so it used {pt.allocation_pct(event['strength']):.0f}% of its capital).")
    if event["reason"] == "TRAILING STOP":
        return "The algorithm closed because price fell 1.5% from the best level since entry (the trailing stop), protecting what it had left."
    return "The algorithm closed because the short and medium averages crossed against the trade, so the trend it was following had ended."


def _algo_act(state, algo):
    cur = state["cursor"]
    a = state["analyses"][cur]
    for e in pt.algo_on_bar(algo, a):
        e.update({"who": "algo", "bar": cur, "why": _why(e, a)})
        state["events"].append(e)
    state["algo"] = algo.d


def _record_equity(state):
    cur = state["cursor"]
    price = state["analyses"][cur]["price"]
    ey = pt.Account(state["you"]).status(price)["portfolio_value"]
    ea = pt.Account(state["algo"]).status(price)["portfolio_value"]
    # keep exactly one equity point per visible bar from the start of play
    idx = cur - HISTORY_BARS
    for lst, v in ((state["eq_you"], ey), (state["eq_algo"], ea)):
        if len(lst) > idx:
            lst[idx] = v
        else:
            lst.append(v)


def get_state(sid=None):
    return storage.load_json(_file(sid), None)


def step(n=1, sid=None):
    with storage.lock():
        state = get_state(sid)
        if not state:
            return None
        last = len(state["bars"]["x"]) - 1
        algo = pt.Account(state["algo"])
        for _ in range(max(1, int(n))):
            if state["cursor"] >= last:
                state["done"] = True
                break
            state["cursor"] += 1
            _algo_act(state, algo)
            _record_equity(state)
        if state["cursor"] >= last:
            state["done"] = True
            state["message"] = "Round finished. Open positions are valued at the last price."
        else:
            state["message"] = "Moved forward."
        storage.save_json(_file(sid), state)
        return state


def act(action, pct, sid=None):
    with storage.lock():
        state = get_state(sid)
        if not state:
            return None, "Start a replay first."
        if state["done"]:
            return state, "This round is over. Start a new one."
        cur = state["cursor"]
        a = state["analyses"][cur]
        price = a["price"]
        you = pt.Account(state["you"])
        pct = max(10, min(100, float(pct or 50)))
        if action in ("buy", "short"):
            if you.d["position"]:
                return state, "You already have a position. Close it first."
            direction = "LONG" if action == "buy" else "SHORT"
            msg = you.open(direction, price, pct, None, f"bar {cur - HISTORY_BARS}")
            state["events"].append({"who": "you", "bar": cur, "type": "OPEN", "direction": direction, "price": price})
        elif action == "close":
            if not you.d["position"]:
                return state, "You have no open position."
            direction = you.d["position"]["direction"]
            pnl = you.close(price, "MANUAL", f"bar {cur - HISTORY_BARS}")
            state["events"].append({"who": "you", "bar": cur, "type": "CLOSE", "direction": direction,
                                    "price": price, "pnl": pnl})
            msg = f"Closed {direction} at {price:,.2f}. {'Profit' if pnl >= 0 else 'Loss'}: Rs{abs(pnl):,.2f} after costs."
        else:
            return state, "Unknown action."
        state["you"] = you.d
        _record_equity(state)
        state["message"] = msg
        storage.save_json(_file(sid), state)
        return state, msg


def public_state(state):
    """What the browser may see: bars up to the current one only."""
    if not state:
        return {"active": False}
    cur = state["cursor"]
    b = state["bars"]
    a = state["analyses"][cur]
    price = a["price"]
    you = pt.Account(state["you"]).status(price)
    algo = pt.Account(state["algo"]).status(price)
    out = {
        "active": True, "done": state["done"], "sample": state.get("sample", False),
        "cursor": cur, "hist_n": HISTORY_BARS, "step": cur - HISTORY_BARS, "steps": len(b["x"]) - 1 - HISTORY_BARS,
        "bars": {k: v[:cur + 1] for k, v in b.items()},
        "analysis": {k: a[k] for k in ("price", "side", "label", "css", "strength", "alloc_pct", "rsi", "adx",
                                       "ma20", "ma100", "ma400", "passed", "lean", "conditions")},
        "you": {k: you[k] for k in ("portfolio_value", "total_pnl", "total_return", "win_rate", "closed_trades",
                                    "position", "unrealised_pnl")},
        "algo": {k: algo[k] for k in ("portfolio_value", "total_pnl", "total_return", "win_rate", "closed_trades",
                                      "position", "unrealised_pnl")},
        "you_trades": you["trade_history"][:12], "algo_trades": algo["trade_history"][:12],
        "events": [e for e in state["events"] if e["bar"] <= cur],
        "eq_you": state["eq_you"], "eq_algo": state["eq_algo"], "message": state.get("message", ""),
    }
    if state["done"]:
        out["reveal"] = state["reveal"]
        diff = round(you["total_return"] - algo["total_return"], 2)
        if diff > 0:
            out["verdict"] = f"You beat the algorithm by {diff} percentage points this round."
        elif diff < 0:
            out["verdict"] = f"The algorithm beat you by {abs(diff)} percentage points this round."
        else:
            out["verdict"] = "You and the algorithm finished level."
    return out
