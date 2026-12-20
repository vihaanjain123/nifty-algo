"""Page templates for NiftyAlgo (Jinja, held in a dict so the app needs no template folder)."""

NAV = [("/", "Home", "home"), ("/dashboard", "Dashboard", "dashboard"), ("/proof", "Proof", "proof"),
       ("/practice", "Practice", "practice"), ("/learn", "Learn", "learn"), ("/settings", "Settings", "settings")]

TEMPLATES = {}

TEMPLATES["base.html"] = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#f4efe6">
<title>{{ title or 'NiftyAlgo' }} - NiftyAlgo</title>
<script>
(function(){
  var html = document.documentElement, qp = new URLSearchParams(location.search);
  var theme = localStorage.getItem('na-theme');
  if (theme) html.setAttribute('data-theme', theme);
  {% if light_default %}else html.setAttribute('data-theme', 'light');{% endif %}
  var p = qp.get('presenter');
  if (p === '1') localStorage.setItem('na-presenter', '1');
  if (p === '0') localStorage.removeItem('na-presenter');
  if (localStorage.getItem('na-presenter') === '1') html.setAttribute('data-presenter', '1');
})();
</script>
<style>{{ CSS|safe }}</style>
</head>
<body>
<header class="nav"><div class="wrap">
  <a class="brand" href="/">NiftyAlgo</a>
  <nav class="links" aria-label="Main">
    {% for href, label, key in NAV %}<a href="{{ href }}"{% if key == active %} aria-current="page"{% endif %}>{{ label }}</a>{% endfor %}
  </nav>
  <div class="navtools">
    {% if ticker %}<div class="ticker"><span class="px">{{ '{:,.0f}'.format(ticker.price) }}</span><span class="chip {{ ticker.css }}">{{ ticker.label }}</span></div>{% endif %}
    <button type="button" id="theme-toggle" class="btn small ghost" aria-label="Switch between light and dark">Dark</button>
    <button type="button" id="presenter-toggle" class="btn small ghost" aria-label="Toggle presenter mode for a big screen">Presenter</button>
  </div>
</div></header>
<main><div class="wrap">
  {% if sample %}<div class="banner">{{ badge or "Sample data is showing because Yahoo Finance could not be reached. These prices and signals are made up." }} <a href="/refresh">Try live data again</a>.</div>{% endif %}
  {% if not sample and not market_open %}<div class="banner quiet">Indian markets are closed right now (NSE trades 9:15am to 3:30pm IST, Monday to Friday). This is the most recent closed candle.</div>{% endif %}
  {% block content %}{% endblock %}
</div></main>
<footer><div class="wrap">
  <p>{{ DISCLAIMER }}</p>
  <p>Practice money is not real money. Nothing here is a recommendation to buy or sell.</p>
  <p>Strategy v{{ STRATEGY.VERSION }} &middot; frozen {{ STRATEGY.FROZEN_DATE }} &middot; forward test from {{ STRATEGY.FORWARD_START }} &middot; <a href="/proof">Proof</a></p>
  <p class="credit">NiftyAlgo &middot; Vihaan Jain &middot; IB MYP Personal Project 2026 &middot;
    <a href="https://github.com/vihaanjain123/nifty-algo">Source on GitHub</a></p>
</div></footer>
<nav class="tabbar" aria-label="Main">
  {% for href, label, key in NAV %}<a href="{{ href }}"{% if key == active %} aria-current="page"{% endif %}>{{ label }}</a>{% endfor %}
</nav>
<script src="/static/plotly.min.js" charset="utf-8"></script>
<script>{{ JS_COMMON|safe }}</script>
{% block scripts %}{% endblock %}
</body>
</html>
"""

TEMPLATES["home.html"] = r"""{% extends "base.html" %}
{% block content %}
<section class="hero-landing">
  <p class="eyebrow">NIFTY 50 trading-algorithm demo &middot; IB MYP Personal Project</p>
  <h1>Watch a rule-based algorithm trade the NIFTY 50 live &mdash; then try to beat it yourself.</h1>
  <p class="lede">Built for anyone, not just traders: every check below is written in plain words, and nothing here ever risks real money.</p>
</section>

{% if not a %}
  <div class="card offset" style="max-width:640px">
    <h2>Warming up</h2>
    <p>The algorithm needs about 420 hourly candles before it can read the market. Refresh in a minute, or check your internet connection.</p>
  </div>
{% else %}
<section class="bento section-gap">
  <div class="s7">
    <p class="muted">Right now &mdash; NIFTY 50 at {{ '{:,.2f}'.format(a.price) }}, hourly candle of {{ a.time_short }}</p>
    <div class="verdict {{ a.css }}" role="status">{{ a.label }}.</div>
    <p class="lede">
      {% if a.side == 'HOLD' %}{{ a.passed }} of 6 checks pass for a {{ a.lean|lower }}, so the algorithm is waiting.
      {% elif a.side == 'LONG' %}All six checks line up for a long. The algorithm would buy now.
      {% else %}All six checks line up for a short. The algorithm would short now.{% endif %}
    </p>
  </div>
  <aside class="s5 card offset">
    <h3>The six checks, right now</h3>
    {% for c in a.conditions %}
    <div class="cond-mini"><span class="mark {{ 'ok' if c.ok else 'no' }}">{{ '✓' if c.ok else '✗' }}</span> {{ c.title }}</div>
    {% endfor %}
    <a class="btn small ghost" href="/dashboard" style="margin-top:14px">See the full dashboard</a>
  </aside>
</section>
{% endif %}

<section class="section-gap">
  <h2>The 60-second tour</h2>
  <div class="bento">
    <div class="s3 card tight"><h4>1. What's a candlestick?</h4><p class="small">{{ candlestick_def }}</p></div>
    <div class="s3 card tight"><h4>2. What are the six checks?</h4><p class="small">Each hour the algorithm checks the big trend, two moving averages, momentum ({{ t('RSI') }}), the newest candle, and whether the market is trending or just choppy. All six have to agree before it trades.</p></div>
    <div class="s3 card tight"><h4>3. What would it do right now?</h4><p class="small">{{ tour_now }}</p></div>
    <div class="s3 card tight"><h4>4. How do I try it?</h4><p class="small">Read <a href="/learn">Learn</a> for the full glossary, or jump straight into <a href="/practice#replay">Replay</a> and trade a hidden stretch of real market hours against the algorithm.</p></div>
  </div>
</section>

<section class="section-gap">
  <h2>Try it yourself</h2>
  <div class="bento">
    <a class="s3 card cta" href="/dashboard"><h3>Dashboard</h3><p class="small muted">The live signal, chart and the algorithm's own account.</p></a>
    <a class="s3 card cta" href="/learn"><h3>Learn</h3><p class="small muted">Eight short lessons, a candlestick guide, a glossary and a quiz.</p></a>
    <a class="s3 card cta" href="/practice"><h3>Practice</h3><p class="small muted">Buy and sell real stocks with Rs1,00,000 of virtual money.</p></a>
    <a class="s3 card cta featured" href="/practice#replay"><h3>Replay &mdash; beat the algorithm</h3><p class="small">Trade a hidden stretch of real market hours, one at a time, against the same rules behind the dashboard.</p></a>
  </div>
</section>

<section class="section-gap">
  <h2>How I tested it</h2>
  <p class="lede"><b>Educational only, not financial advice.</b></p>
  <p>In a locked three-period test across 25 liquid NIFTY stocks (training, then validation, then one look at a final period the rules had never seen &mdash; see <code>backtest_multi.py</code>), <b>no setting of these rules was profitable after realistic trading costs</b> (0.03% per side). That's the headline finding of this project, not a footnote: it's easy to tune a strategy until it looks good on old data, and hard to make it hold up on new data. These rules didn't.</p>
  <p class="muted small">A simpler single-instrument backtest on the NIFTY 50 itself (see <code>results_summary.txt</code>) shows a similar pattern: +2.87% in training versus +10.08% for simply buying and holding, then +0.84% in testing versus &minus;10.76% for buy-and-hold &mdash; sometimes avoiding the worst of a falling market, never reliably beating it.</p>
  <p>The Learn page's <a href="/learn#backtest">backtesting lesson</a> explains why this happens, and why a negative result like this is still a useful one.</p>
</section>

<section class="section-gap">
  <h2>About the project</h2>
  <p><b>Learning goal:</b> understand how rule-based trading systems are actually tested, and why a strategy that looks good on past data can still fail on data it has never seen.</p>
  <p><b>Product goal:</b> a dashboard a non-trader can understand in under a minute, plus a hands-on way to feel what the algorithm feels &mdash; Practice and the Replay mode above.</p>
  <p class="muted small">It started in June 2026 as small daily scripts (kept in <code>archive/</code> for the record), then a first full ruleset and early backtests that looked promising &mdash; until a proper train/test split exposed overfitting. An early attempt to deploy on Render failed over a Python version mismatch, the schedule slipped more than once, and the app was eventually rebuilt from scratch into the version running here.</p>
</section>
{% endblock %}
"""

TEMPLATES["dashboard.html"] = r"""{% extends "base.html" %}
{% block content %}
{% if not a %}
  <h1>Warming up</h1>
  <p class="lede">The algorithm needs about 420 hourly candles before it can read the market. Refresh in a minute, or check your internet connection.</p>
{% else %}
<section class="bento">
  <div class="s7">
    <p class="muted">NIFTY 50, hourly candle of {{ a.time_short }} &middot; strategy v{{ STRATEGY.VERSION }} (frozen {{ STRATEGY.FROZEN_DATE }})</p>
    <div class="verdict {{ a.css }}" role="status">{{ a.label }}.</div>
    <p class="lede">
      {% if a.side == 'HOLD' %}{{ a.passed }} of 6 checks pass for a {{ a.lean|lower }}, so the algorithm waits.
      {% elif a.side == 'LONG' %}All six checks line up for a long. The algorithm would buy now.
      {% else %}All six checks line up for a short. The algorithm would short now.{% endif %}
    </p>
    <p><span class="bignum">{{ '{:,.2f}'.format(a.price) }}</span> <span class="muted">where the index is now</span></p>
  </div>
  <aside class="s5 card offset overlap">
    <h3>Position size</h3>
    {% if a.strength %}
      <div class="bignum">{{ a.strength }}<span class="muted small"> / 100 signal strength</span></div>
      <div class="sizebar" role="img" aria-label="{{ a.alloc_pct }} percent of capital in use"><span class="used" style="width: {{ a.alloc_pct }}%"></span><span class="free"></span></div>
      <p>The paper trader would put <b>{{ a.alloc_pct }}%</b> of its capital to work and keep the rest as cash.</p>
    {% else %}
      <p>No signal, so the algorithm holds only cash. When one appears, its strength from 0 to 100 sets how much capital goes in, between 20% and 80%.</p>
      <div class="sizebar" role="img" aria-label="No capital in use"><span class="free"></span></div>
    {% endif %}
    <p class="small muted">It never uses all of its money, so one wrong trade can only do limited damage. {{ t('Position size', 'Learn about position size') }}.</p>
  </aside>
</section>

<section class="section-gap">
  <h2>What the algorithm sees</h2>
  <p class="muted">Hourly candles with the {{ t('MA20', '20-bar') }} and {{ t('MA100', '100-bar') }} averages. The slow 400-bar line works in the background.</p>
  <div id="chart"></div>
</section>

<section class="bento section-gap">
  <div class="s5">
    <h2>The six checks</h2>
    <p class="muted small">The market is leaning {{ a.lean|lower }} right now. Tap a row to see what it means.</p>
    {% for c in a.conditions %}
    <details class="cond"><summary>
      <span class="mark {{ 'ok' if c.ok else 'no' }}">{{ '✓' if c.ok else '✗' }}</span>
      <span class="ttl">{{ c.title }}</span></summary>
      <div class="more"><p class="val">{{ c.value }}</p><p>{{ c.plain }}</p><p class="small">Word to know: {{ t(c.term) }}</p></div>
    </details>
    {% endfor %}
  </div>
  <div class="s7 stack">
    <div class="card tight">
      <h3>The numbers</h3>
      <dl class="ind">
        <div><dt>Price</dt><dd>{{ '{:,.2f}'.format(a.price) }}</dd></div>
        <div><dt>{{ t('RSI') }}</dt><dd>{{ a.rsi }}</dd></div>
        <div><dt>{{ t('MA20') }}</dt><dd>{{ '{:,.0f}'.format(a.ma20) }}</dd></div>
        <div><dt>{{ t('ADX') }}</dt><dd>{{ a.adx }}</dd></div>
        <div><dt>{{ t('MA100') }}</dt><dd>{{ '{:,.0f}'.format(a.ma100) }}</dd></div>
        <div><dt>Choppy-market filter</dt><dd class="{{ 'pos' if a.not_choppy else 'neg' }}">{{ 'Clear' if a.not_choppy else 'Choppy' }}</dd></div>
        <div><dt>{{ t('MA400') }}</dt><dd>{{ '{:,.0f}'.format(a.ma400) }}</dd></div>
        <div><dt>Bounce-back filter</dt><dd class="{{ 'pos' if a.not_recovering else 'neg' }}">{{ 'No bounce' if a.not_recovering else 'Recovering' }}</dd></div>
      </dl>
    </div>
    <div class="card line">
      <h3>When the algorithm gets out</h3>
      <p>It leaves a trade when the 20-bar and 100-bar averages cross against it, or when price moves {{ '%g' % (STRATEGY.TRAILING_STOP_PCT * 100) }}% against it from its best level since entry (a {{ t('Trailing stop') }}). It always holds at least {{ STRATEGY.MIN_HOLD_BARS }} hourly candles, and after a stop it waits {{ STRATEGY.COOLDOWN_BARS }} candles before trading again. Every order fills at the next candle's open.</p>
    </div>
  </div>
</section>

<section class="section-gap">
  {% include "_record_summary.html" %}
</section>

<section class="bento section-gap">
  <div class="s7 scroll">
    <h2>Signal history</h2>
    <table>
      <tr><th>Time</th><th class="num">Price</th><th>Signal</th><th class="num">Strength</th></tr>
      {% for h in history %}
      <tr><td>{{ h.time }}</td><td class="num">{{ '{:,.2f}'.format(h.price) }}</td><td>{{ h.label }}</td><td class="num">{{ h.strength or '' }}</td></tr>
      {% else %}<tr><td colspan="4" class="muted">History fills in as new hourly candles arrive.</td></tr>{% endfor %}
    </table>
  </div>
  <div class="s5 card line">
    <h3>New here?</h3>
    <p>The <a href="/learn">Learn page</a> explains every word on this screen, and the <a href="/practice#replay">Practice replay</a> lets you trade a hidden stretch of real market hours while the algorithm trades beside you.</p>
    <a class="btn" href="/practice#replay">Try a replay</a>
  </div>
</section>
{% endif %}
{% endblock %}
{% block scripts %}
{% if a %}<script>NA.plot('chart', NA.candleTraces({{ chart|tojson }}), {height: 430});</script>{% endif %}
{% endblock %}
"""

TEMPLATES["practice.html"] = r"""{% extends "base.html" %}
{% block content %}
<h1>Practice</h1>
<p class="lede">Trade with virtual money, watch the algorithm do the same, and see who does better.</p>
{% if ps.sample %}<div class="banner">Stock prices are sample values because Yahoo Finance could not be reached - <a href="/refresh">try again</a>.</div>{% endif %}
<div class="tabs" role="tablist">
  <button role="tab" data-tab="portfolio" aria-selected="true">My portfolio</button>
  <button role="tab" data-tab="algo" aria-selected="false">Algorithm account</button>
  <button role="tab" data-tab="replay" aria-selected="false">Replay against the algorithm</button>
</div>

<div data-panel="portfolio">
  <div class="bento">
    <form class="s4 card offset" id="buyform" method="post" action="/practice/buy">
      <h2>Buy</h2>
      <div class="field"><label for="b-name">Stock</label>
        <select id="b-name" name="name">{% for n in ps.names %}<option>{{ n }}</option>{% endfor %}</select></div>
      <div class="field"><label for="b-qty">Quantity</label>
        <div class="qty"><button type="button" id="b-minus" aria-label="One less">&minus;</button>
          <input id="b-qty" name="qty" type="number" min="1" value="1">
          <button type="button" id="b-plus" aria-label="One more">+</button>
          <button type="button" id="b-max" style="width:64px">Max</button></div></div>
      <p class="small muted">Price <b id="b-price"></b>. You pay <b id="b-total"></b> including a 0.03% cost.</p>
      <button class="btn buy" type="submit">Buy</button>
      {% if a %}<p class="small muted" style="margin-top:16px">For the NIFTY, the algorithm currently says <b>{{ a.label }}</b>. {{ t('Long', 'Buying') }} is what you do when you expect a rise.</p>{% endif %}
    </form>
    <div class="s8">
      <div class="kpis">
        <div><p class="muted small">Total value</p><div class="bignum">{{ '₹{:,.0f}'.format(ps.total) }}</div></div>
        <div><p class="muted small">Cash</p><div class="bignum">{{ '₹{:,.0f}'.format(ps.cash) }}</div></div>
        <div><p class="muted small">Profit or loss</p><div class="bignum {{ 'pos' if ps.pnl >= 0 else 'neg' }}">{{ '₹{:,.0f}'.format(ps.pnl) }}</div></div>
        <div><p class="muted small">Return</p><div class="bignum {{ 'pos' if ps.return_pct >= 0 else 'neg' }}">{{ '{:+.2f}'.format(ps.return_pct) }}%</div></div>
      </div>
      <h3 style="margin-top:30px">What you own</h3>
      <div class="scroll"><table>
        <tr><th>Stock</th><th class="num">Qty</th><th class="num">Average</th><th class="num">Now</th><th class="num">Profit or loss</th><th></th></tr>
        {% for h in ps.holdings %}
        <tr><td>{{ h.name }}</td><td class="num">{{ h.qty }}</td><td class="num">{{ '{:,.2f}'.format(h.avg) }}</td><td class="num">{{ '{:,.2f}'.format(h.price) }}</td>
          <td class="num {{ 'pos' if h.pnl >= 0 else 'neg' }}">{{ '₹{:,.0f}'.format(h.pnl) }} ({{ '{:+.1f}'.format(h.pnl_pct) }}%)</td>
          <td><form method="post" action="/practice/sell" class="row" style="flex-wrap:nowrap">
            <input type="hidden" name="name" value="{{ h.name }}"><input type="number" name="qty" min="1" max="{{ h.qty }}" value="{{ h.qty }}" style="width:84px" aria-label="Quantity to sell">
            <button class="btn small ghost" type="submit">Sell</button></form></td></tr>
        {% else %}<tr><td colspan="6" class="muted">You don't own anything yet. Pick a stock on the left and press Buy.</td></tr>{% endfor %}
      </table></div>
      <div class="row" style="margin-top:14px"><form method="post" action="/practice/reset"><button class="btn small ghost" type="submit">Start over with Rs1,00,000</button></form></div>
    </div>
    <div class="s12 scroll">
      <h3>Your trades</h3>
      <table><tr><th>Time</th><th>Action</th><th>Stock</th><th class="num">Qty</th><th class="num">Price</th><th class="num">Result</th></tr>
        {% for h in ps.history[:15] %}
        <tr><td>{{ h.time }}</td><td>{{ h.action }}</td><td>{{ h.name }}</td><td class="num">{{ h.qty }}</td><td class="num">{{ '{:,.2f}'.format(h.price) }}</td>
          <td class="num {{ '' if h.pnl is none else ('pos' if h.pnl >= 0 else 'neg') }}">{{ '' if h.pnl is none else '₹{:,.0f}'.format(h.pnl) }}</td></tr>
        {% else %}<tr><td colspan="6" class="muted">No trades yet.</td></tr>{% endfor %}
      </table>
    </div>
  </div>
</div>

<div data-panel="algo" hidden>
  {% include "_record_summary.html" %}
</div>

<div data-panel="replay" id="replay" hidden>
  <div id="rp-empty" class="card offset" style="max-width:720px">
    <h2>Trade a hidden stretch of the market</h2>
    <p>You get 120 hours of real NIFTY candles, then play forward one hour at a time. You and the algorithm both start with Rs1,00,000 and trade the same hours. The dates are hidden until the end, so you can't rely on remembering what happened.</p>
    <p class="muted">Buy if you expect a rise, short if you expect a fall, close when you want out. Choose how much of your money to use before each trade.</p>
    <button class="btn" id="rp-new">Start a round</button>
  </div>
  <div id="rp-live" hidden>
    <div class="bento">
      <div class="s8">
        <div class="row" style="justify-content:space-between"><b id="rp-progress"></b><span class="muted" id="rp-msg"></span></div>
        <div id="rp-chart"></div>
      </div>
      <div class="s4 stack">
        <div class="card offset">
          <h3>Move time</h3>
          <div class="row"><button class="btn small ghost" data-n="1">1 hour</button><button class="btn small ghost" data-n="7">1 day</button><button class="btn small ghost" data-n="35">1 week</button></div>
          <h3 style="margin-top:22px">Your trade</h3>
          <div class="field"><label for="rp-pct">Money to use: <span id="rp-pct-out">50%</span></label><input id="rp-pct" type="range" min="10" max="100" step="10" value="50"></div>
          <div class="row"><button class="btn buy small" data-act="buy">Buy</button><button class="btn short small" data-act="short">Short</button><button class="btn small ghost" data-act="close">Close</button></div>
        </div>
        <div class="card">
          <h3>The algorithm right now</h3>
          <p><span id="rp-signal" class="chip hold">Hold</span> <span class="muted small" id="rp-strength"></span></p>
          <div id="rp-conds"></div>
        </div>
      </div>
      <div class="s12 card vs" style="padding:0"><div id="rp-you"></div><div id="rp-algo"></div></div>
      <div class="s6 card"><h3>Account value over the round</h3><div id="rp-eq"></div></div>
      <div class="s6 card"><h3>What the algorithm did, and why</h3><div id="rp-events"></div></div>
      <div class="s6 scroll"><h3>Your trades</h3><table><tr><th>Action</th><th>Side</th><th class="num">Price</th><th class="num">Result</th></tr><tbody id="rp-you-trades"></tbody></table></div>
      <div class="s6 scroll"><h3>Algorithm trades</h3><table><tr><th>Action</th><th>Side</th><th class="num">Price</th><th class="num">Result</th></tr><tbody id="rp-algo-trades"></tbody></table></div>
      <div class="s12" id="rp-end" hidden>
        <div class="done-banner"><h2 id="rp-verdict"></h2><p id="rp-reveal" class="muted"></p><button class="btn" id="rp-new2">Start another round</button></div>
      </div>
    </div>
  </div>
</div>
{% endblock %}
{% block scripts %}
<script>window.PRICES = {{ prices|tojson }}; window.CASH = {{ ps.cash }};</script>
<script>{{ JS_PRACTICE|safe }}</script>
<script>{{ JS_REPLAY|safe }}</script>
<script>NA.tabs(document.querySelector('.tabs'));</script>
{% endblock %}
"""

TEMPLATES["learn.html"] = r"""{% extends "base.html" %}
{% block content %}
<div class="bento">
  <aside class="s3"><nav class="toc" aria-label="On this page">
    <a href="#start">Start here</a>
    <a href="#lessons">Eight short lessons</a>
    <a href="#candles">Candlestick guide</a>
    <a href="#glossary">Glossary</a>
    <a href="#quiz">Quiz</a>
  </nav></aside>
  <div class="s9">
    <section id="start">
      <h1>Learn how the market, and this algorithm, work</h1>
      <p class="lede">You don't need finance experience. Read the lessons in order, check the candlestick guide when a pattern name appears, and finish with the quiz.</p>
      <p class="muted">Dotted words anywhere in the app show a definition when you hover over them or tap them.</p>
    </section>

    <section id="lessons" class="section-gap">
      <h2>Eight short lessons</h2>
      {% for l in lessons %}
      <article class="lesson" id="{{ l.id }}">
        <h3>{{ loop.index }}. {{ l.title }}</h3>
        {% for p in l.body %}<p>{{ p }}</p>{% endfor %}
        <a class="btn small ghost" href="{{ l.try[1] }}">{{ l.try[0] }}</a>
      </article>
      {% endfor %}
    </section>

    <section id="candles" class="section-gap">
      <h2>Candlestick guide</h2>
      <p class="muted">Green means the price closed higher than it opened; red means lower. The first eight patterns are the ones the algorithm looks for. None of them is a promise of what comes next.</p>
      <div class="patgrid">
        {% for p in patterns %}
        <div class="pat card {{ 'big' if loop.index <= 2 }} {{ 'wide' if loop.last }}">
          <div>{{ p.svg|safe }}</div>
          <div><h4 style="font:700 1rem var(--sans)">{{ p.name }}<span class="tag {{ p.bias }}">{{ {'bull': 'often bullish', 'bear': 'often bearish', 'neutral': 'undecided'}[p.bias] }}</span></h4>
          <p class="small muted" style="margin:.3em 0 0">{{ p.text }}{% if p.used %} <b>Used by the algorithm.</b>{% endif %}</p></div>
        </div>
        {% endfor %}
      </div>
    </section>

    <section id="glossary" class="section-gap">
      <h2>Glossary</h2>
      <div class="field" style="max-width:360px"><label for="gl-search">Search a word</label><input id="gl-search" type="search" placeholder="RSI, stop loss, short"></div>
      {% for term, d in glossary %}
      <div class="gl-item"><b>{{ term }}</b><p style="margin:.25em 0 0">{{ d[0] }}</p><p class="muted small" style="margin:.2em 0 0">Example: {{ d[1] }}</p></div>
      {% endfor %}
    </section>

    <section id="quiz" class="section-gap">
      <h2>Quiz</h2>
      <p class="muted">Ten questions. You get the explanation after each answer.</p>
      <div id="quiz-box">
        {% for q in quiz %}
        <div class="quiz-q" data-answer="{{ q.answer }}">
          <b>{{ loop.index }}. {{ q.q }}</b>
          {% for o in q.options %}<button type="button" class="opt" data-i="{{ loop.index0 }}">{{ o }}</button>{% endfor %}
          <p class="why" hidden>{{ q.why }}</p>
        </div>
        {% endfor %}
        <p id="quiz-result" class="done-banner" hidden></p>
      </div>
      <button class="btn small ghost" id="quiz-again" type="button" style="margin-top:16px">Try again</button>
    </section>
  </div>
</div>
{% endblock %}
{% block scripts %}<script>{{ JS_LEARN|safe }}</script>{% endblock %}
"""

TEMPLATES["settings.html"] = r"""{% extends "base.html" %}
{% block content %}
<h1>Settings</h1>
<p class="lede">Set up email for the daily summary and for a warning if the forward test's hourly checks stop. Trade and signal alerts for the forward test are sent by the GitHub Actions workflow, using the repository's secrets.</p>
<div class="bento section-gap">
  {% if public_site %}
  <div class="s7 card offset">
    <h2>Email alerts</h2>
    <p class="muted">Status: <b class="{{ 'pos' if cfg.ready else 'neg' }}">{{ 'Ready' if cfg.ready else 'Not set up yet' }}</b></p>
    <p>This is the public exhibition site, so email alerts can only be turned on by whoever runs the server, using environment variables - not from this page. That way no visitor can read, change or disable anyone else's alerts.</p>
    <p class="small muted">Running your own copy locally? Clone the repo and this page becomes fully editable.</p>
  </div>
  {% else %}
  <form class="s7 card offset" method="post" action="/settings">
    <h2>Email alerts</h2>
    <p class="muted">Status: <b class="{{ 'pos' if cfg.ready else 'neg' }}">{{ 'Ready' if cfg.ready else 'Not set up yet' }}</b>
      {% if cfg.from_env %}<span class="small"> (using the EMAIL_ settings of this computer or server)</span>{% endif %}</p>
    <div class="field"><label for="s-sender">Send from (Gmail address)</label><input id="s-sender" name="sender" type="email" value="{{ cfg.sender }}" autocomplete="off"></div>
    <div class="field"><label for="s-pass">Gmail app password</label><input id="s-pass" name="password" type="password" placeholder="{{ 'Saved. Leave blank to keep it.' if cfg.has_password else '16-character app password' }}" autocomplete="new-password">
      <p class="small muted" style="margin:.4em 0 0">Create one at myaccount.google.com/apppasswords. It needs 2-Step Verification. Never use your normal Gmail password.</p></div>
    <div class="field"><label for="s-to">Send to (separate several addresses with commas)</label><input id="s-to" name="receiver" value="{{ cfg.receiver }}" autocomplete="off"></div>
    <div class="field"><label><input type="checkbox" name="daily" style="width:auto" {% if cfg.daily %}checked{% endif %}> Also send a daily summary on weekdays</label>
      <input name="daily_time" type="time" value="{{ cfg.daily_time }}" style="max-width:160px;margin-top:8px" aria-label="Daily summary time"></div>
    <div class="row"><button class="btn" type="submit">Save</button><button class="btn ghost" type="submit" formaction="/settings/test">Save and send a test email</button></div>
  </form>
  {% endif %}
  <div class="s5 stack">
    <div class="card line"><h3>Where your data is kept</h3><p class="small">Practice trades, the algorithm account and your email settings are saved in a folder called <b>niftyalgo_data</b> on the computer running this app. On a free web host that folder can be wiped when the app restarts, so keep the email values in the host's environment settings instead.</p></div>
    <div class="card line"><h3>How often it checks</h3><p class="small">The forward test runs on GitHub Actions 5 minutes after every hourly NSE candle closes, whether or not this app is running, and emails entries, exits, signal changes and errors. While this app is running it also refreshes the signal on screen every hour and emails a warning if the forward test has had no successful check for 3 market hours.</p></div>
  </div>
</div>
{% endblock %}
"""

TEMPLATES["error.html"] = r"""{% extends "base.html" %}
{% block content %}
<h1>Something went wrong</h1>
<p class="lede">{{ message }}</p>
<p class="muted">The full error is in the server log, not shown here. If this keeps happening, that's worth reporting.</p>
<a class="btn" href="/">Back to the dashboard</a>
{% endblock %}
"""

# ---------------------------------------------------------------- forward-test record
# A short summary of the real forward record, shown on the Dashboard and Practice pages.
TEMPLATES["_record_summary.html"] = r"""
<div class="card offset">
  <h2>The algorithm's forward paper test</h2>
  <p class="muted small">Strategy v{{ rec.version }} (frozen {{ rec.frozen }}). Rs{{ '{:,.0f}'.format(rec.capital0) }} of paper money from {{ rec.start }}.
    Every hourly check is run and committed to GitHub automatically, so every version of this site shows the same record.</p>
  <p><span class="dot {{ rec.health }}" aria-hidden="true"></span> {{ rec.health_text }}</p>
  <div class="statgrid">
    <div><span class="muted small">Portfolio value</span><b>{{ '₹{:,.0f}'.format(rec.stats.equity) }}</b><span class="small">{{ '{:+.2f}'.format(rec.stats.total_return) }}%</span></div>
    <div><span class="muted small">NIFTY buy-and-hold</span><b>{{ '₹{:,.0f}'.format(rec.stats.buy_hold) }}</b><span class="small">{{ '{:+.2f}'.format(rec.stats.buy_hold_return) }}%</span></div>
    <div><span class="muted small">Completed trades</span><b>{{ rec.stats.trades }}</b><span class="small">{{ rec.checks }} checks logged</span></div>
  </div>
  {% if rec.position %}<p class="small"><b>Open {{ rec.position.direction|lower }}</b> (trade #{{ rec.position.trade_id }}) since {{ rec.position.entry_time }} at {{ '{:,.2f}'.format(rec.position.entry_price) }}, {{ rec.position.alloc_pct }}% of capital.</p>{% endif %}
  <a class="btn small" href="/proof">See every trade on the Proof page</a>
</div>
"""

TEMPLATES["proof.html"] = r"""{% extends "base.html" %}
{% block content %}
<section>
  <p class="eyebrow">Forward paper test &middot; real, live, append-only</p>
  <h1>Proof</h1>
  <p class="lede">Every hour NSE is open, an automated GitHub workflow checks the newest closed NIFTY 50 candle with the frozen rules below and commits the result to the public repository. Nothing on this page is chosen, edited or filtered by hand. Losing trades are shown exactly like winning ones.</p>
</section>

<section class="bento section-gap">
  <div class="s4 card tight">
    <h3>Strategy version</h3>
    <p class="bignum" style="margin:0">v{{ rec.version }}</p>
    <p class="small">Frozen {{ rec.frozen }} (git tag <code>strategy-v{{ rec.version }}-frozen</code>). Rules: <a href="https://github.com/{{ rec.repo }}/blob/main/strategy_config.json">strategy_config.json</a>.</p>
  </div>
  <div class="s4 card tight">
    <h3>Forward test started: {{ rec.start }}</h3>
    <p class="small">{{ rec.days }} day{{ '' if rec.days == 1 else 's' }} running &middot; {{ rec.checks }} hourly checks completed &middot; {{ rec.skipped }} skipped (each with a reason)</p>
    <p class="small muted">Starting capital Rs{{ '{:,.0f}'.format(rec.capital0) }} paper money. Costs {{ rec.cost }} per side.</p>
  </div>
  <div class="s4 card tight">
    <h3><span class="dot {{ rec.health }}" aria-hidden="true"></span> System health</h3>
    <p class="small">Last checked: {{ rec.last_checked or 'not yet' }}{% if rec.last_checked %} IST{% endif %}</p>
    <p class="small">{{ rec.health_text }}</p>
    <p class="small muted">Record read from {{ rec.source }}. <a href="https://github.com/{{ rec.repo }}/commits/main/data/forward/v{{ rec.version }}">Commit history</a> &middot; <a href="https://github.com/{{ rec.repo }}/actions">Workflow runs</a></p>
  </div>
</section>

<section class="section-gap">
  <h2>Results so far</h2>
  {% if rec.stats.too_few %}<div class="banner">Too few trades to draw conclusions. {{ rec.stats.trades }} completed trade{{ '' if rec.stats.trades == 1 else 's' }} so far; at least 30 are needed before the numbers below say much about the strategy.</div>{% endif %}
  <div class="statgrid wide">
    <div><span class="muted small">Completed trades</span><b>{{ rec.stats.trades }}</b><span class="small">{{ rec.stats.wins }} gain, {{ rec.stats.losses }} loss or zero</span></div>
    <div><span class="muted small">Win rate</span><b>{{ 'n/a' if rec.stats.win_rate is none else rec.stats.win_rate ~ '%' }}</b></div>
    <div><span class="muted small">Average gain</span><b>{{ 'n/a' if rec.stats.avg_win is none else '₹{:,.0f}'.format(rec.stats.avg_win) }}</b></div>
    <div><span class="muted small">Average loss</span><b>{{ 'n/a' if rec.stats.avg_loss is none else '₹{:,.0f}'.format(rec.stats.avg_loss) }}</b></div>
    <div><span class="muted small">Profit factor</span><b>{{ 'n/a' if rec.stats.profit_factor is none else rec.stats.profit_factor }}</b></div>
    <div><span class="muted small">Strategy return</span><b>{{ '{:+.2f}'.format(rec.stats.total_return) }}%</b><span class="small">{{ '₹{:,.0f}'.format(rec.stats.equity) }}</span></div>
    <div><span class="muted small">NIFTY buy-and-hold</span><b>{{ '{:+.2f}'.format(rec.stats.buy_hold_return) }}%</b><span class="small">{{ '₹{:,.0f}'.format(rec.stats.buy_hold) }}</span></div>
    <div><span class="muted small">Max drawdown</span><b>{{ 'n/a' if rec.stats.max_drawdown is none else '{:.2f}'.format(rec.stats.max_drawdown) ~ '%' }}</b><span class="small">buy-and-hold {{ 'n/a' if rec.stats.buy_hold_max_drawdown is none else '{:.2f}'.format(rec.stats.buy_hold_max_drawdown) ~ '%' }}</span></div>
  </div>
  <p class="small muted">Computed only from trades recorded in this forward test (not from any backtest). Fees paid: ₹{{ '{:,.2f}'.format(rec.stats.fees) }}.</p>
</section>

<section class="section-gap">
  <h2>Equity vs NIFTY buy-and-hold</h2>
  <p class="small muted">Both start with Rs{{ '{:,.0f}'.format(rec.capital0) }} on {{ rec.start }}. One point per hourly candle.</p>
  {% if rec.equity.x %}<div id="proof-chart" class="chart" style="height:360px"></div>
  {% else %}<div class="card tight muted">The chart fills in from the first hourly check on {{ rec.start }}.</div>{% endif %}
</section>

{% if rec.position or rec.pending %}
<section class="section-gap card tight line">
  {% if rec.position %}<p><b>Open trade #{{ rec.position.trade_id }}: {{ rec.position.direction }}</b> since {{ rec.position.entry_time }} IST at {{ '{:,.2f}'.format(rec.position.entry_price) }} &middot; {{ rec.position.alloc_pct }}% of capital (₹{{ '{:,.0f}'.format(rec.position.invested) }}) &middot; held {{ rec.position.bars }} bar{{ '' if rec.position.bars == 1 else 's' }} &middot; trailing stop now {{ '{:,.2f}'.format(rec.position.stop) }}. It appears in the table below once it closes.</p>{% endif %}
  {% if rec.pending %}<p><b>Order waiting:</b> {{ rec.pending.type|lower }} {{ rec.pending.direction or '' }} decided on the {{ rec.pending.signal_time }} candle{% if rec.pending.reason %} ({{ rec.pending.reason }}){% endif %}. It fills at the next candle's open.</p>{% endif %}
</section>
{% endif %}

<section class="section-gap">
  <div class="row-between">
    <h2>Every trade, newest first</h2>
    <a class="btn small ghost" href="/proof/trades.csv" download>Export CSV</a>
  </div>
  <p class="small muted">Green = closed with a gain, red = closed with a loss, grey = zero. Times are IST. Each trade's signal is decided on a closed candle and filled at the next candle's open.</p>
  <div class="scroll">
  <table class="trades">
    <tr><th>#</th><th>Dir.</th><th>Signal</th><th>Entry</th><th class="num">Entry price</th><th class="num">Strength</th><th class="num">Size</th><th class="num">Capital used</th><th class="num">Stop</th><th>Exit</th><th class="num">Exit price</th><th>Exit reason</th><th class="num">Bars</th><th class="num">Fees</th><th class="num">P&amp;L</th><th class="num">P&amp;L %</th><th class="num">Running capital</th><th></th></tr>
    {% for t_ in rec.trades %}
    <tr class="{{ t_.css }}">
      <td>{{ t_.trade_id }}</td><td>{{ t_.direction }}</td><td>{{ t_.signal_time_ist }}</td><td>{{ t_.entry_time_ist }}</td>
      <td class="num">{{ t_.entry_price }}</td><td class="num">{{ t_.strength }}</td><td class="num">{{ t_.position_size_pct }}%</td>
      <td class="num">{{ t_.capital_used_inr }}</td><td class="num">{{ t_.stop_level_at_exit }}</td><td>{{ t_.exit_time_ist }}</td>
      <td class="num">{{ t_.exit_price }}</td><td>{{ t_.exit_reason }}</td><td class="num">{{ t_.bars_held }}</td>
      <td class="num">{{ t_.fees_inr }}</td><td class="num"><b>{{ t_.pnl_inr }}</b></td><td class="num">{{ t_.pnl_pct }}%</td><td class="num">{{ t_.running_capital_inr }}</td>
      <td><button type="button" class="btn small ghost why-btn" aria-expanded="false" aria-controls="why-{{ t_.trade_id }}">Why?</button></td>
    </tr>
    <tr class="why-row" id="why-{{ t_.trade_id }}" hidden><td colspan="18">
      <div class="bento">
        {% for label, w in [('Why it entered', t_.why_entry), ('Why it exited', t_.why_exit)] %}
        <div class="s6">
          <h4>{{ label }} &mdash; candle {{ w.bar_time_ist if w else '?' }}</h4>
          {% if w %}
          <p class="small">Close {{ w.close }} &middot; MA20 {{ w.ma20 }} &middot; MA100 {{ w.ma100 }} &middot; MA400 {{ w.ma400 }} &middot; RSI {{ w.rsi }} &middot; ADX {{ w.adx }} &middot; ATR10 {{ w.atr10 }} &middot; MA gap {{ w.ma_separation_pct }}% &middot; MA20 crosses {{ w.ma20_crosses }} &middot; candle: {{ w.pattern }}</p>
          <ul class="filters">{% for key, name in FILTER_NAMES %}<li class="{{ 'ok' if w[key] == 'True' else 'no' }}">{{ '✓' if w[key] == 'True' else '✗' }} {{ name }}</li>{% endfor %}</ul>
          <p class="small"><b>Signal:</b> {{ w.signal }} (strength {{ w.strength }}) &middot; <b>Action:</b> {{ w.action }}</p>
          {% else %}<p class="small muted">No logged check for this candle.</p>{% endif %}
        </div>
        {% endfor %}
      </div>
    </td></tr>
    {% else %}
    <tr><td colspan="18" class="muted">No completed trades yet. A trade appears here, win or lose, as soon as it closes.</td></tr>
    {% endfor %}
  </table>
  </div>
</section>

<section class="bento section-gap">
  <div class="s7 scroll">
    <h2>Latest hourly checks</h2>
    <table>
      <tr><th>Candle</th><th>Checked</th><th class="num">Close</th><th>Signal</th><th>What it did</th></tr>
      {% for s in rec.recent %}
      <tr><td>{{ s.bar_time_ist or '-' }}</td><td>{{ s.check_time_ist }}</td><td class="num">{{ s.close }}</td><td>{{ s.signal or s.status }}</td><td class="small">{{ s.note or s.action }}</td></tr>
      {% else %}<tr><td colspan="5" class="muted">No checks logged yet.</td></tr>{% endfor %}
    </table>
    <p class="small"><a href="/proof/signals_log.csv" download>Download the full check log (CSV)</a> &middot; <a href="/proof/equity_curve.csv" download>equity curve (CSV)</a></p>
  </div>
  <div class="s5">
    <h2>Heartbeat</h2>
    <pre class="heartbeat">{% for l in rec.heartbeat %}{{ l }}
{% else %}No runs yet.{% endfor %}</pre>
    <h3>How to check this yourself</h3>
    <p class="small">Every check is a timestamped commit by GitHub Actions in the public repository, and trades are only ever appended. Clone the repo and run <code>python verify_log.py</code>: it recomputes every trade from the record and compares the files with every earlier commit.</p>
  </div>
</section>
<p class="small muted">Paper trading for education only. No real money. Not financial advice.</p>
{% endblock %}
{% block scripts %}
<script>
(function(){
  const eq = {{ rec.equity|tojson }};
  if (eq.x && eq.x.length && document.getElementById('proof-chart')) {
    NA.plot('proof-chart', [
      {type:'scatter', mode:'lines', x:eq.x, y:eq.strategy, name:'Strategy v{{ rec.version }} (paper)', line:{color:NA.C.sand, width:2}},
      {type:'scatter', mode:'lines', x:eq.x, y:eq.buy_hold, name:'NIFTY 50 buy-and-hold', line:{color:NA.C.muted, width:1.6, dash:'dash'}}
    ], {yaxis:{gridcolor:NA.C.rule, zeroline:false, side:'right', tickprefix:'₹'}});
  }
  document.querySelectorAll('.why-btn').forEach(function(b){
    b.addEventListener('click', function(){
      const row = document.getElementById(b.getAttribute('aria-controls'));
      row.hidden = !row.hidden;
      b.setAttribute('aria-expanded', String(!row.hidden));
    });
  });
})();
</script>
{% endblock %}
"""
