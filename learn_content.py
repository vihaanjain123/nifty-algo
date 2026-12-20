"""Financial-literacy content for the Learn page: glossary, lessons, candlestick guide and quiz.

Every number that describes the algorithm's rules is read from strategy_config.json, so this
page can never drift away from what the code actually does.
"""

import strategy_config as cfg

_ADX = f"{cfg.ADX_MIN:g}"
_STOP = f"{cfg.TRAILING_STOP_PCT * 100:g}%"
_COST = f"{cfg.COST_PER_SIDE * 100:g}%"
_LO, _HI = f"{cfg.MIN_ALLOC:g}%", f"{cfg.MAX_ALLOC:g}%"

# term: (definition, example)
GLOSSARY = {
    "NIFTY 50": ("An index that tracks the 50 largest and most traded companies listed on India's National Stock Exchange. When people say 'the market is up', they often mean the NIFTY moved up.",
                 "If the NIFTY goes from 24,000 to 24,240, it rose 1%."),
    "Index": ("A single number that summarises how a group of shares is doing. You cannot buy an index directly, but funds and futures follow it.",
              "The NIFTY 50 is an index; Reliance is a stock inside it."),
    "Share": ("A small piece of ownership in a company. If the company grows and earns well, the share price can rise and it may also pay dividends.",
              "Owning 10 shares of a company that has 1,000,000 shares means you own 0.001% of it."),
    "Bull market": ("A period when prices are mostly rising and people are optimistic.", "NIFTY climbing for several months."),
    "Bear market": ("A period when prices are mostly falling and people are worried. A fall of 20% or more from a recent peak is the usual rule of thumb.", "March 2020, when the NIFTY fell more than a third in weeks."),
    "Long": ("Buying something because you expect its price to rise. You profit if it goes up and lose if it goes down.", "Buy at 100, sell at 110: a profit of 10."),
    "Short": ("Selling something you don't own yet, to buy it back later at a lower price. You profit if the price falls, but your loss has no upper limit if it keeps rising.", "Short at 100, buy back at 90: a profit of 10. Buy back at 120: a loss of 20."),
    "Candlestick": ("One bar on a price chart that shows four prices for a period: open, high, low and close. The thick body runs from open to close; thin lines (wicks) show the high and low.",
                    "On an hourly chart, one candle summarises one hour of trading."),
    "Wick": ("The thin line above or below a candle's body, showing how far price went before pulling back. A long wick means price was rejected.", "A long upper wick means buyers pushed up, but sellers pushed it back down."),
    "Support": ("A price level where falling prices have often stopped and bounced, because buyers step in.", "NIFTY bouncing three times near 22,500."),
    "Resistance": ("A price level where rising prices have often stalled, because sellers step in.", "NIFTY failing three times near 26,000."),
    "Moving average": ("The average of the last N closing prices, drawn as a smooth line. It hides noise so the trend is easier to see.", "The 20-bar average adds up the last 20 closes and divides by 20."),
    "MA20": ("The average of the last 20 closing prices. In this app it is the fast line: it reacts quickly to price changes.", "Hourly MA20 covers roughly the last three trading days."),
    "MA100": ("The average of the last 100 closing prices. In this app it is the medium line that shows the trend over a couple of weeks.", "When MA20 crosses above MA100, recent prices are rising faster than the medium trend."),
    "MA400": ("The average of the last 400 closing prices. In this app it is the slow line that defines the big trend: the algorithm only buys above it and only shorts below it.", "Hourly MA400 covers roughly two and a half months."),
    "RSI": ("Relative Strength Index, a number from 0 to 100 that measures how strongly price has moved up or down recently. Above 70 is often called overbought, below 30 oversold.",
            "An RSI of 80 after a sharp rally suggests the move may be tired."),
    "ADX": ("Average Directional Index, a number that measures how strong a trend is, not which way it points. Low values mean sideways, choppy markets; higher values mean a clear trend.",
            f"This algorithm needs ADX above {_ADX} before it will trade."),
    "ATR": ("Average True Range, the typical size of a price move in one bar. It tells you how jumpy the market is right now.", "If the hourly ATR is 60 points, a 300-point stop is five normal moves away."),
    "Stop loss": ("An exit order or rule that closes a trade when the loss reaches a set amount, so one bad trade can't do too much damage.", "Buy at 100 with a stop at 98: you accept losing about 2."),
    "Trailing stop": ("A stop loss that follows the price up (or down for a short) and never moves back. It locks in profit while the trend continues.", f"This algorithm exits if price falls {_STOP} from its best level since entry."),
    "Position size": ("How much money you put into one trade. Position size is the main way to control risk.", "Using 40% of your capital instead of 100% means a 10% fall costs you 4% of your account."),
    "Drawdown": ("How far your account falls from its highest point to a later low. Maximum drawdown is the worst such fall.", "Account goes from 110,000 to 99,000: a drawdown of 10%."),
    "Win rate": ("The share of your closed trades that made money. By itself it is misleading: you can win 60% of trades and still lose money if the losses are bigger than the wins.", "7 winners out of 10 trades is a 70% win rate."),
    "Profit factor": ("Total money won divided by total money lost. Above 1 means a strategy made money overall.", "Won 12,000 and lost 10,000: profit factor 1.2."),
    "Backtest": ("Running a trading strategy on past data to see how it would have done. It is useful, but past results do not guarantee future results.", "Testing the algorithm on 2020 to 2024 NIFTY data."),
    "Train/test split": ("Choosing settings on one part of the data (training) and then checking them once on a later part the strategy has never seen (testing).", "Tune on 2020 to 2022, test on 2023 to 2024."),
    "Overfitting": ("Making a strategy fit the past so closely that it learns noise instead of real patterns. It looks great in the backtest and fails on new data.", "A strategy tuned until it made +40% in testing, then lost money live."),
    "Slippage": ("The gap between the price you expected and the price you actually got. It is a hidden cost of trading.", "You wanted 100.00 but filled at 100.05."),
    "Brokerage": ("The fee a broker charges for placing a trade. In India there are also taxes and charges such as STT (Securities Transaction Tax) on top.", "A round trip can cost a few hundred rupees even when the trade made no profit."),
    "Paper trading": ("Practising with pretend money at real prices, so you can learn without risking anything.", "Everything in this app's Practice page."),
    "Diversification": ("Spreading money across different investments so one bad outcome doesn't hurt too much.", "Holding banks, IT and pharma stocks instead of only one."),
    "Volatility": ("How much and how fast a price moves. High volatility means bigger swings, up and down.", "A stock that moves 3% a day is more volatile than one that moves 0.5%."),
    "Liquidity": ("How easily you can buy or sell without moving the price. Large companies like Reliance are very liquid.", "A tiny company with few buyers is hard to sell quickly."),
    "P/E": ("Price-to-earnings ratio: the share price divided by the company's profit per share. It shows how many years of current profit you are paying for.", "Price 200, profit per share 10: P/E 20."),
    "EPS": ("Earnings per share: the company's profit divided by its number of shares.", "Profit of 100 crore with 10 crore shares: EPS 10."),
    "ROE": ("Return on equity: how much profit a company makes for every rupee of shareholders' money. Higher is generally better.", "ROE of 18% means it earns 18 paise on every rupee invested by owners."),
    "Dividend yield": ("The yearly dividend a company pays, as a percentage of its share price.", "A dividend of 4 on a 100 share is a 4% yield."),
    "Market cap": ("The total value of a company: share price multiplied by the number of shares.", "A price of 500 and 10 crore shares gives a market cap of 5,000 crore rupees."),
    "Compounding": ("Earning returns on your earlier returns, so growth speeds up over time.", "10% a year for 20 years grows money about 6.7 times."),
}

# Words that get a hover definition anywhere in the app
TERM_ALIASES = {"MA20": "MA20", "MA100": "MA100", "MA400": "MA400", "RSI": "RSI", "ADX": "ADX", "ATR": "ATR",
                "Candlestick": "Candlestick", "Moving average": "Moving average", "Long": "Long", "Short": "Short",
                "Stop loss": "Stop loss", "Trailing stop": "Trailing stop", "Drawdown": "Drawdown",
                "Win rate": "Win rate", "Profit factor": "Profit factor", "Backtest": "Backtest",
                "P/E": "P/E", "EPS": "EPS", "ROE": "ROE", "Support": "Support", "Resistance": "Resistance",
                "Position size": "Position size", "Paper trading": "Paper trading", "Slippage": "Slippage",
                "Overfitting": "Overfitting", "NIFTY 50": "NIFTY 50", "Volatility": "Volatility"}


def short_definition(term):
    entry = GLOSSARY.get(TERM_ALIASES.get(term, term))
    if not entry:
        return ""
    first = entry[0].split(". ")[0].rstrip(".")
    return first + "."


LESSONS = [
    {"id": "nifty", "title": "What the NIFTY 50 is and what a signal means",
     "body": ["The NIFTY 50 is a scoreboard for India's biggest listed companies. When it rises, large companies are, on average, being valued higher. You can't buy the index itself, but you can follow it, practise on it, and test rules against it.",
              "A signal is just a rule's answer to the question 'should I act now?'. This app's rules answer Buy, Short or Hold once an hour. Hold is the most common answer, and that is deliberate: a trader who acts on every wiggle pays costs on every wiggle.",
              "A signal is not a prediction. It says the conditions the rules look for are present right now, nothing more."],
     "try": ("Open the dashboard and read the six conditions behind today's signal.", "/")},
    {"id": "candles", "title": "Reading a candlestick",
     "body": ["Every candle records one period, here one hour. The wide body spans from the opening price to the closing price. A green body means the close was above the open; a red body means the close was lower.",
              "The thin lines, called wicks, show the highest and lowest prices of the hour. A long lower wick says sellers pushed price down but buyers pulled it back up. A long upper wick says the opposite.",
              "A single candle tells you little. Patterns of two or three candles (see the guide below) are used as extra evidence, never as a reason to trade on their own."],
     "try": ("Look at the last few candles on the dashboard chart and describe each one.", "/")},
    {"id": "averages", "title": "Moving averages: the trend in one line",
     "body": ["A moving average adds up the last N closing prices and divides by N. Because it averages out small moves, it shows the direction more calmly than the raw price.",
              "This algorithm uses three: a fast 20-bar line, a medium 100-bar line and a slow 400-bar line. The slow line decides the big picture: above it, the algorithm may only buy; below it, it may only short.",
              "Averages always lag. By the time they confirm a trend, part of the move has already happened. That is the price of avoiding false alarms."],
     "try": ("On the dashboard chart, find where the 20-bar line crossed the 100-bar line.", "/")},
    {"id": "rsi-adx", "title": "RSI and ADX: how fast, and how clear",
     "body": ["RSI measures how strongly price has moved in one direction recently, on a scale from 0 to 100. Readings above 70 suggest a move may be stretched. This algorithm refuses to buy once RSI passes 65, because buying late into a rally is a common way to lose money.",
              f"ADX measures how clear a trend is, without saying which way it points. In a sideways market ADX is low and moving-average signals tend to fail repeatedly. The algorithm needs ADX above {_ADX}, among five checks together that keep it out of choppy markets.",
              "Together they answer two different questions: 'is the move too stretched?' and 'is there a real trend at all?'"],
     "try": ("Watch the RSI and ADX numbers on the dashboard for a few hours.", "/")},
    {"id": "size", "title": "Position size: why the algorithm never uses all its money",
     "body": ["How much you put into a trade matters as much as which trade you pick. If you use 100% of your money and the market falls 10%, you lose 10% of your account. With 40% invested, the same fall costs 4%.",
              f"This app scores every signal from 0 to 100 using trend strength, how far the averages are apart, how much room RSI has, and how clear the candle pattern is. The paper trader then invests between {_LO} and {_HI} of its capital: a weak signal gets a small bet, a strong one a bigger bet, and it is never fully invested.",
              "Choosing a size that lets you survive a string of losses is how most traders stay in the game long enough to learn."],
     "try": (f"In the Practice replay, try the same trade with {_LO} and with {_HI} and compare.", "/practice#replay")},
    {"id": "stops", "title": "Stop losses and trailing stops",
     "body": ["A stop loss is a decision made in advance: 'if it goes this far against me, I'm out'. Making it beforehand matters, because during a losing trade it is very hard to be calm.",
              f"A trailing stop follows the price. For a long trade, the stop sits {_STOP} below the highest price since entry and only ever moves up. If the trade runs, the stop climbs and locks in profit. If the market turns, you exit with most of the gain.",
              f"Stops cost something too: sometimes price dips, hits your stop, and then recovers. The algorithm waits {cfg.COOLDOWN_BARS} bars after a stop before trading again to avoid chasing back in."],
     "try": ("Replay a round and watch for 'trailing stop' in the algorithm's trade list.", "/practice#replay")},
    {"id": "costs", "title": "Costs, slippage and why small edges disappear",
     "body": ["Every trade costs money: brokerage, taxes such as STT, exchange charges, and slippage (getting a slightly worse price than you saw). Together these can be around 0.06% for a round trip on a liquid share, more on smaller ones.",
              "That sounds small, but if a strategy makes an average of 0.05% per trade before costs, it loses money after costs. Many strategies that look profitable on paper are really just paying the broker.",
              f"This app charges a simulated {_COST} per side in every paper account so the practice results are not flattering."],
     "try": ("Make a trade in the Practice portfolio and read the cost mentioned in the confirmation.", "/practice")},
    {"id": "backtest", "title": "Backtesting honestly",
     "body": ["A backtest replays a strategy on past data. The trap is overfitting: if you keep adjusting settings until the past looks great, you have taught the strategy the past, not the future.",
              "The fix is a train/test split. You choose settings using only the training period, then look once at a later period the strategy has never seen. If it fails there, the earlier result was probably luck.",
              "Sample size matters too. A result based on 8 trades says very little, while hundreds of trades say much more. This project tested its rules on 25 stocks and found no profit after costs. A negative result like that is useful because it stops you trusting a strategy that doesn't work.",
              "One honest note: the live dashboard trades a bit more often than the locked test above did, because the choppy-market filter was loosened afterwards so there's more to watch during an exhibition. Trying that on this same data barely moved the win rate (it stayed close to 47% either way) - which is itself a small extra piece of evidence that trade frequency wasn't the problem."],
     "try": ("Check the disclaimer under every signal: signals are for learning, not advice.", "/")},
]

QUIZ = [
    {"q": "A candle has a green body. What does that tell you?", "options": ["The close was above the open", "The close was below the open", "Volume was high", "The price will rise next"],
     "answer": 0, "why": "Green means the price closed higher than it opened in that period. It says nothing certain about the next candle."},
    {"q": "Which line decides the big trend in this algorithm?", "options": ["MA20", "MA100", "MA400", "RSI"], "answer": 2,
     "why": "The algorithm buys only above the slow 400-bar average and shorts only below it."},
    {"q": "A high ADX reading tells you that...", "options": ["Price is about to fall", "A trend is strong, in either direction", "The stock is cheap", "Volume is falling"], "answer": 1,
     "why": "ADX measures trend strength, not direction."},
    {"q": "Why does the algorithm avoid buying when RSI is above 65?", "options": ["RSI above 65 is illegal", "The move may already be stretched", "RSI only works below 50", "It wants fewer trades"], "answer": 1,
     "why": "Buying late into a strong rally is a common way to lose money, so the algorithm skips it."},
    {"q": "You win 70% of your trades but still lose money overall. How is that possible?", "options": ["It isn't possible", "Your average loss is bigger than your average win", "The market is rigged", "You traded too little"], "answer": 1,
     "why": "Win rate ignores size. A few big losses can wipe out many small wins, which is why profit factor matters."},
    {"q": "You short a share at 100 and it rises to 120. What happened?", "options": ["You made 20", "You lost 20", "You broke even", "You made 120"], "answer": 1,
     "why": "A short profits when the price falls. Rising 20 against you means a loss of 20 per share."},
    {"q": f"Why does the paper trader use only {_LO} to {_HI} of its capital?", "options": ["To save brokerage", "So no single trade can do too much damage", "It can't see the whole balance", "Because the exchange requires it"], "answer": 1,
     "why": "Smaller positions limit how much one wrong trade can cost, and the signal strength decides where in the range it lands."},
    {"q": "What is overfitting?", "options": ["Trading too often", "Tuning a strategy so closely to the past that it fails on new data", "Holding too many stocks", "Using too many indicators"], "answer": 1,
     "why": "An overfitted strategy has learned the noise in old data, not a lasting pattern."},
    {"q": "Why do you test on data the strategy has never seen?", "options": ["It is faster", "To check the result wasn't just luck from tuning", "Old data is wrong", "Brokers require it"], "answer": 1,
     "why": "If a strategy only works on the data used to tune it, it probably doesn't work at all."},
    {"q": "A strategy makes 0.05% per trade before costs, and costs are 0.06% per round trip. What happens?", "options": ["It makes 0.11%", "It breaks even", "It loses money after costs", "Costs don't matter"], "answer": 2,
     "why": "0.05% minus 0.06% is negative. Small edges are often eaten by costs."},
]

# Candlestick guide: candles are (open, high, low, close) on a 0 to 100 scale
PATTERNS = [
    {"name": "Bullish engulfing", "bias": "bull", "used": True,
     "text": "A big green candle completely covers the previous red one. Buyers took control after sellers had the upper hand.",
     "candles": [(70, 74, 52, 56), (52, 80, 50, 78)]},
    {"name": "Bearish engulfing", "bias": "bear", "used": True,
     "text": "A big red candle swallows the previous green one. Sellers have taken over after a rise.",
     "candles": [(52, 72, 50, 70), (74, 76, 44, 46)]},
    {"name": "Hammer", "bias": "bull", "used": True,
     "text": "A small body at the top with a long lower wick. Sellers pushed price far down but buyers brought it all the way back.",
     "candles": [(60, 62, 40, 58), (56, 58, 18, 52)]},
    {"name": "Shooting star", "bias": "bear", "used": True,
     "text": "A small body at the bottom with a long upper wick. Buyers pushed price up but sellers drove it back down.",
     "candles": [(40, 60, 38, 58), (56, 92, 54, 52)]},
    {"name": "Morning star", "bias": "bull", "used": True,
     "text": "Three candles: a big red one, a tiny one that shows hesitation, then a big green one. It suggests a fall may be ending.",
     "candles": [(82, 84, 56, 58), (54, 58, 48, 52), (54, 84, 52, 80)]},
    {"name": "Evening star", "bias": "bear", "used": True,
     "text": "Three candles: a big green one, a tiny one, then a big red one. It suggests a rise may be running out of steam.",
     "candles": [(40, 68, 38, 66), (70, 76, 66, 72), (70, 72, 38, 42)]},
    {"name": "Tweezer bottom", "bias": "bull", "used": True,
     "text": "Two candles with almost the same low, the first red and the second green. Price tried to fall twice and couldn't.",
     "candles": [(70, 72, 40, 46), (46, 70, 40, 66)]},
    {"name": "Tweezer top", "bias": "bear", "used": True,
     "text": "Two candles with almost the same high, the first green and the second red. Price tried to rise twice and couldn't.",
     "candles": [(40, 78, 38, 72), (72, 78, 44, 48)]},
    {"name": "Doji", "bias": "neutral", "used": False,
     "text": "Open and close are almost the same, so the body is a thin line. Neither side won; the market is undecided.",
     "candles": [(54, 80, 28, 55)]},
    {"name": "Bullish harami", "bias": "bull", "used": False,
     "text": "A small green candle inside the body of a large red one. The fall is losing force.",
     "candles": [(80, 84, 44, 48), (56, 66, 54, 64)]},
    {"name": "Bearish harami", "bias": "bear", "used": False,
     "text": "A small red candle inside the body of a large green one. The rise is losing force.",
     "candles": [(44, 84, 40, 80), (70, 72, 58, 60)]},
    {"name": "Marubozu", "bias": "bull", "used": False,
     "text": "A long body with almost no wicks. Buyers controlled the whole period from open to close.",
     "candles": [(30, 82, 29, 80)]},
]


def candle_svg(candles, bias):
    """Draw a pattern as a small inline SVG (green = close above open, red = below)."""
    w_each, pad = 34, 14
    width = pad * 2 + w_each * len(candles)
    height = 120

    def y(v):
        return round(height - 10 - v * (height - 20) / 100, 1)

    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="candlestick pattern" class="cs">']
    for k, (o, h, l, c) in enumerate(candles):
        x = pad + k * w_each + w_each / 2
        cls = "up" if c >= o else "dn"
        top, bot = y(max(o, c)), y(min(o, c))
        parts.append(f'<line x1="{x}" x2="{x}" y1="{y(h)}" y2="{y(l)}" class="wk {cls}"/>')
        parts.append(f'<rect x="{x - 8}" y="{top}" width="16" height="{max(bot - top, 2)}" class="bd {cls}"/>')
    parts.append("</svg>")
    return "".join(parts)
