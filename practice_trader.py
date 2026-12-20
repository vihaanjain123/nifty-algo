"""
Practice portfolio: buy and sell real Indian stocks with Rs1,00,000 of virtual money.
Prices are real (Yahoo Finance, a few minutes delayed). A 0.03% cost is charged per side.

Each visitor gets their own portfolio, kept in its own file named by a `sid` (a random id
in their browser's session cookie - see app.py). Callers that don't pass one (direct use,
tests) share a "default" portfolio.
"""

from datetime import datetime

import yfinance as yf

import algo_core as core
import storage

from strategy_config import COST_PER_SIDE, STARTING_CAPITAL as START_CASH  # noqa: E402


def _file(sid):
    return f"practice_{sid or 'default'}.json"

SYMBOLS = {
    "NIFTY 50 (index units)": "^NSEI",
    "Laurus Labs": "LAURUSLABS.NS", "Tilaknagar Industries": "TI.NS", "NRB Bearings": "NRBBEARING.NS",
    "ICICI Bank": "ICICIBANK.NS", "APL Apollo Tubes": "APLAPOLLO.NS",
    "Reliance Industries": "RELIANCE.NS", "TCS": "TCS.NS", "HDFC Bank": "HDFCBANK.NS",
    "Infosys": "INFY.NS", "ITC": "ITC.NS", "Bharti Airtel": "BHARTIARTL.NS",
}
SAMPLE_PRICES = {"^NSEI": 24000, "LAURUSLABS.NS": 950, "TI.NS": 520, "NRBBEARING.NS": 310, "ICICIBANK.NS": 1350,
                 "APLAPOLLO.NS": 1780, "RELIANCE.NS": 1450, "TCS.NS": 3300, "HDFCBANK.NS": 1000,
                 "INFY.NS": 1500, "ITC.NS": 410, "BHARTIARTL.NS": 1950}


NETWORK_TIMEOUT = 10  # seconds - fail fast on bad venue wifi instead of hanging a request


def _fetch_price(ticker):
    try:
        df = yf.download(ticker, period="5d", interval="1d", progress=False, timeout=NETWORK_TIMEOUT)
        if hasattr(df.columns, "get_level_values"):
            df.columns = df.columns.get_level_values(0)
        price = float(df["Close"].dropna().iloc[-1])
        return round(price, 2), False
    except Exception:
        return float(SAMPLE_PRICES.get(ticker, 1000)), True


def _fetch_all():
    out = {}
    try:
        df = yf.download(list(SYMBOLS.values()), period="5d", interval="1d", progress=False,
                         group_by="ticker", threads=True, timeout=NETWORK_TIMEOUT)
        for name, t in SYMBOLS.items():
            try:
                out[name] = (round(float(df[t]["Close"].dropna().iloc[-1]), 2), False)
            except Exception:
                out[name] = _fetch_price(t)
    except Exception:
        out = {n: (float(SAMPLE_PRICES.get(t, 1000)), True) for n, t in SYMBOLS.items()}
    return out


def all_prices():
    return core.cached("prices_all", 120, _fetch_all)


def price_of(name):
    """(price, is_sample) for a stock name from SYMBOLS. Cached for 2 minutes."""
    return all_prices()[name]


def _load(sid):
    d = storage.load_json(_file(sid), None)
    if d and "cash" in d and "holdings" in d:
        return d
    return {"cash": START_CASH, "holdings": {}, "history": []}


def buy(sid, name, qty):
    if name not in SYMBOLS:
        return False, "Pick a stock from the list."
    if qty < 1:
        return False, "Quantity must be at least 1."
    price, _ = price_of(name)
    cost = round(qty * price * (1 + COST_PER_SIDE), 2)
    with storage.lock():
        d = _load(sid)
        if cost > d["cash"]:
            return False, f"Not enough virtual cash: you need Rs{cost:,.2f} but have Rs{d['cash']:,.2f}."
        h = d["holdings"].get(name, {"qty": 0, "avg": 0.0})
        total_qty = h["qty"] + qty
        h["avg"] = round((h["avg"] * h["qty"] + price * qty) / total_qty, 2)
        h["qty"] = total_qty
        d["holdings"][name] = h
        d["cash"] = round(d["cash"] - cost, 2)
        d["history"].append({"time": datetime.now().strftime("%Y-%m-%d %H:%M"), "action": "BUY", "name": name,
                             "qty": qty, "price": price, "pnl": None})
        storage.save_json(_file(sid), d)
    return True, f"Bought {qty} x {name} at Rs{price:,.2f} (total Rs{cost:,.2f} including 0.03% cost)."


def sell(sid, name, qty):
    with storage.lock():
        d = _load(sid)
        h = d["holdings"].get(name)
        if not h:
            return False, f"You don't own any {name}."
        if qty < 1:
            return False, "Quantity must be at least 1."
        if qty > h["qty"]:
            return False, f"You only own {h['qty']} of {name}."
        price, _ = price_of(name)
        proceeds = round(qty * price * (1 - COST_PER_SIDE), 2)
        pnl = round(proceeds - qty * h["avg"] * (1 + COST_PER_SIDE), 2)
        h["qty"] -= qty
        if h["qty"] == 0:
            del d["holdings"][name]
        d["cash"] = round(d["cash"] + proceeds, 2)
        d["history"].append({"time": datetime.now().strftime("%Y-%m-%d %H:%M"), "action": "SELL", "name": name,
                             "qty": qty, "price": price, "pnl": pnl})
        storage.save_json(_file(sid), d)
    sign = "profit" if pnl >= 0 else "loss"
    return True, f"Sold {qty} x {name} at Rs{price:,.2f}. Your {sign}: Rs{abs(pnl):,.2f} after costs."


def reset(sid):
    with storage.lock():
        storage.save_json(_file(sid), {"cash": START_CASH, "holdings": {}, "history": []})


def status(sid):
    d = _load(sid)
    rows, invested_value, sample = [], 0.0, False
    for name, h in d["holdings"].items():
        price, s = price_of(name)
        sample = sample or s
        value = round(price * h["qty"], 2)
        pnl = round((price - h["avg"]) * h["qty"], 2)
        invested_value += value
        rows.append({"name": name, "qty": h["qty"], "avg": h["avg"], "price": price, "value": value, "pnl": pnl,
                     "pnl_pct": round((price / h["avg"] - 1) * 100, 2) if h["avg"] else 0})
    total = round(d["cash"] + invested_value, 2)
    closed = [t for t in d["history"] if t["action"] == "SELL"]
    wins = [t for t in closed if t["pnl"] > 0]
    return {
        "cash": d["cash"], "holdings": rows, "total": total, "pnl": round(total - START_CASH, 2),
        "return_pct": round((total / START_CASH - 1) * 100, 2),
        "win_rate": round(len(wins) / len(closed) * 100, 1) if closed else 0, "closed": len(closed),
        "history": list(reversed(d["history"])), "sample": sample, "names": list(SYMBOLS),
    }
