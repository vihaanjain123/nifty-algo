"""
Paper-trading accounts for NiftyAlgo.

`Account` is a small simulated trading account. It is used three times:
  - the live "Algorithm's account" (saved to disk, trades every new hourly bar),
  - the "You" account in a Practice replay,
  - the "Algorithm" account in a Practice replay.

Position size depends on signal strength: allocation = 20% + 60% x strength/100,
so the algorithm never puts all of its capital into one trade. Simulated costs of
0.03% per side are charged.

Educational paper trading only - not financial advice.
"""

from datetime import datetime

import algo_core as core
import storage

from strategy_config import COST_PER_SIDE, MAX_ALLOC, MIN_ALLOC, STARTING_CAPITAL  # noqa: E402  (frozen v1.0)
FILE = "paper_trades.json"


def allocation_pct(strength):
    """Percent of capital for a signal of this strength (0-100)."""
    s = max(0.0, min(100.0, float(strength or 0)))
    return round(MIN_ALLOC + (MAX_ALLOC - MIN_ALLOC) * s / 100, 1)


def fresh_state():
    return {"starting_capital": STARTING_CAPITAL, "capital": STARTING_CAPITAL, "position": None,
            "trade_history": [], "cooldown": 0, "last_bar": None}


class Account:
    def __init__(self, state=None):
        self.d = state if state else fresh_state()
        self.d.setdefault("cooldown", 0)
        self.d.setdefault("last_bar", None)

    # ---- trading
    def open(self, direction, price, alloc_pct, strength=None, when=None):
        when = when or datetime.now().strftime("%Y-%m-%d %H:%M")
        invested = round(self.d["capital"] * alloc_pct / 100, 2)
        units = round(invested / price, 4)
        self.d["position"] = {
            "direction": direction, "entry_price": round(price, 2), "units": units, "invested": invested,
            "strength": None if strength is None else int(strength), "alloc_pct": round(alloc_pct, 1),
            "time": when, "extreme": round(price, 2), "bars": 0,
        }
        self.d["trade_history"].append({
            "timestamp": when, "type": "OPEN", "direction": direction, "entry_price": round(price, 2),
            "exit_price": None, "units": units, "invested": invested,
            "strength": None if strength is None else int(strength), "pnl": None})
        return f"Opened {direction} at {price:,.2f} using {alloc_pct:.0f}% of capital (Rs{invested:,.0f})"

    def unrealised(self, price):
        p = self.d["position"]
        if not p:
            return 0.0
        move = price - p["entry_price"] if p["direction"] == "LONG" else p["entry_price"] - price
        return move * p["units"]

    def close(self, price, reason="SIGNAL", when=None):
        when = when or datetime.now().strftime("%Y-%m-%d %H:%M")
        p = self.d["position"]
        pnl = round(self.unrealised(price) - p["invested"] * COST_PER_SIDE * 2, 2)
        self.d["capital"] = round(self.d["capital"] + pnl, 2)
        self.d["trade_history"].append({
            "timestamp": when, "type": "CLOSE", "direction": p["direction"], "entry_price": p["entry_price"],
            "exit_price": round(price, 2), "units": p["units"], "invested": p["invested"],
            "strength": p.get("strength"), "pnl": pnl, "reason": reason})
        self.d["position"] = None
        return pnl

    def status(self, price):
        unreal = round(self.unrealised(price), 2)
        value = round(self.d["capital"] + unreal, 2)
        closed = [t for t in self.d["trade_history"] if t["type"] == "CLOSE"]
        wins = [t for t in closed if t["pnl"] > 0]
        pnl = round(value - self.d["starting_capital"], 2)
        return {
            "portfolio_value": value, "total_pnl": pnl,
            "total_return": round(pnl / self.d["starting_capital"] * 100, 2),
            "win_rate": round(len(wins) / len(closed) * 100, 1) if closed else 0,
            "closed_trades": len(closed), "cash_capital": self.d["capital"],
            "position": self.d["position"], "unrealised_pnl": unreal,
            "trade_history": list(reversed(self.d["trade_history"])),
        }


def algo_on_bar(acct, analysis):
    """Let the algorithm act on one new hourly bar. Returns a list of events that happened."""
    events = []
    price, when = analysis["price"], analysis["time"]
    d = acct.d
    if d["cooldown"] > 0:
        d["cooldown"] -= 1
    pos = d["position"]
    if pos:
        pos["bars"] = pos.get("bars", 0) + 1
        long_ = pos["direction"] == "LONG"
        pos["extreme"] = max(pos.get("extreme", price), price) if long_ else min(pos.get("extreme", price), price)
        stop = pos["extreme"] * (1 - core.TRAILING_STOP_PCT) if long_ else pos["extreme"] * (1 + core.TRAILING_STOP_PCT)
        stop_hit = price < stop if long_ else price > stop
        trend_flipped = (not analysis["ma_signal"]) if long_ else (not analysis["ma_signal_short"])
        if pos["bars"] >= core.MIN_HOLD_BARS and (stop_hit or trend_flipped):
            reason = "TRAILING STOP" if stop_hit else "SIGNAL"
            direction = pos["direction"]
            pnl = acct.close(price, reason, when)
            if stop_hit:
                d["cooldown"] = core.COOLDOWN_BARS
            events.append({"type": "CLOSE", "direction": direction, "price": price, "reason": reason, "pnl": pnl})
    elif d["cooldown"] == 0 and analysis["side"] in ("LONG", "SHORT"):
        acct.open(analysis["side"], price, allocation_pct(analysis["strength"]), analysis["strength"], when)
        events.append({"type": "OPEN", "direction": analysis["side"], "price": price, "strength": analysis["strength"]})
    return events


# ---------------------------------------------------------------- live algorithm account
def _live():
    state = storage.load_json(FILE, None)
    if state and all(k in state for k in ("starting_capital", "capital", "position", "trade_history")):
        return Account(state)
    if state:
        storage.save_json("paper_trades_old.json", state)
    return Account()


def process_bar(analysis):
    """Called every hour (and on page loads). Each hourly bar is processed exactly once."""
    if not analysis:
        return []
    with storage.lock():
        acct = _live()
        if acct.d["last_bar"] == analysis["time"]:
            return []
        events = algo_on_bar(acct, analysis)
        acct.d["last_bar"] = analysis["time"]
        storage.save_json(FILE, acct.d)
    for e in events:
        print(f"[algo] {e}")
    return events


def get_portfolio_status(price):
    with storage.lock():
        return _live().status(price)


def reset_live():
    with storage.lock():
        storage.save_json(FILE, fresh_state())
