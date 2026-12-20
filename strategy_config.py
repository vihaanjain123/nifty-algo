"""
Loads strategy_config.json - the ONE place the frozen strategy's parameters live.

Everything else (algo_core, paper_trader, the forward-test engine, the Learn page, the Proof
page) reads its numbers from here, so the code and the explanations can never disagree.
"""

import json
import os

ROOT = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(ROOT, "strategy_config.json")

with open(CONFIG_FILE, encoding="utf-8") as _f:
    CONFIG = json.load(_f)

VERSION = CONFIG["version"]
FROZEN_DATE = CONFIG["frozen_date"]
FORWARD_START = CONFIG["forward_start"]
SYMBOL = CONFIG["symbol"]

STARTING_CAPITAL = float(CONFIG["starting_capital_inr"])
COST_PER_SIDE = float(CONFIG["cost_per_side"])
MIN_ALLOC = float(CONFIG["min_alloc_pct"])
MAX_ALLOC = float(CONFIG["max_alloc_pct"])
TRAILING_STOP_PCT = float(CONFIG["trailing_stop_pct"])
MIN_HOLD_BARS = int(CONFIG["min_hold_bars"])
COOLDOWN_BARS = int(CONFIG["cooldown_bars"])

MA_FAST = int(CONFIG["ma_fast"])
MA_MID = int(CONFIG["ma_mid"])
MA_SLOW = int(CONFIG["ma_slow"])
RSI_PERIOD = int(CONFIG["rsi_period"])
ADX_PERIOD = int(CONFIG["adx_period"])
ATR_PERIOD = int(CONFIG["atr_period"])

ADX_MIN = CONFIG["adx_min"]
MA_SEPARATION_MIN = CONFIG["ma_separation_min_pct"]
SWING_MIN_PCT = CONFIG["swing_min_pct"]
ATR_JUSTIFIED_MULT = CONFIG["atr_justified_mult"]
MAX_MA20_CROSSES = int(CONFIG["max_ma20_crosses"])
RECOVERY_TOLERANCE = CONFIG["recovery_tolerance"]

RSI_LONG = (CONFIG["rsi_long_low"], CONFIG["rsi_long_high"])
RSI_SHORT = (CONFIG["rsi_short_low"], CONFIG["rsi_short_high"])
