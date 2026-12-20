"""CSS and JavaScript for NiftyAlgo. Kept in Python strings so the app stays a few plain files."""

CSS = r"""
:root{
  --ink:#ffffff; --bark:#ffffff; --bark2:#f2f5f9; --rule:#e4e8ef;
  --text:#1a2129; --muted:#4b5768; --sand:#3772c4; --sand-deep:#d7e6f7;
  --buy:#128a5e; --short:#d33034; --hold:#4b5768; --focus:#1d5fc2;
  --radius:10px; --radius-sm:6px;
  --shadow:0 1px 2px rgba(16,24,40,.04), 0 1px 3px rgba(16,24,40,.08);
  --serif:-apple-system,system-ui,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;
  --sans:-apple-system,system-ui,'Segoe UI',Roboto,Helvetica,Arial,sans-serif;
}
/* Dark theme: follows the OS by default, or the saved choice from the Dark/Light button. */
@media (prefers-color-scheme:dark){
  :root:not([data-theme=light]){
    --ink:#0d1117; --bark:#151b23; --bark2:#1c232c; --rule:#2b333e;
    --text:#eef2f7; --muted:#99a3b1; --sand:#5b9df5; --sand-deep:#1f3a5e;
    --buy:#39d98a; --short:#ff6b6b; --hold:#99a3b1; --focus:#7fb4ff;
    --shadow:0 1px 2px rgba(0,0,0,.3), 0 2px 6px rgba(0,0,0,.35);
  }
}
:root[data-theme=dark]{
  --ink:#0d1117; --bark:#151b23; --bark2:#1c232c; --rule:#2b333e;
  --text:#eef2f7; --muted:#99a3b1; --sand:#5b9df5; --sand-deep:#1f3a5e;
  --buy:#39d98a; --short:#ff6b6b; --hold:#99a3b1; --focus:#7fb4ff;
  --shadow:0 1px 2px rgba(0,0,0,.3), 0 2px 6px rgba(0,0,0,.35);
}
*{box-sizing:border-box}
html{background:var(--ink);scroll-behavior:smooth}
body{margin:0;background:var(--ink);color:var(--text);font:400 15px/1.55 var(--sans);font-variant-numeric:tabular-nums;-webkit-font-smoothing:antialiased;padding-bottom:70px}
a{color:var(--sand);text-underline-offset:3px}
h1,h2,h3,h4{font-family:var(--serif);font-weight:600;letter-spacing:-.01em;margin:0;line-height:1.2}
h1{font-size:clamp(2rem,4.6vw,3.1rem);font-weight:650}
h2{font-size:1.55rem}
h3{font-size:1.15rem}
p{margin:0 0 .8em}
.muted{color:var(--muted)}
.small{font-size:.84rem}
.wrap{max-width:1240px;margin:0 auto;padding:0 28px}
:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
[hidden]{display:none!important}

/* ---- top bar ---- */
.nav{position:sticky;top:0;z-index:40;background:color-mix(in srgb, var(--ink) 90%, transparent);-webkit-backdrop-filter:blur(14px) saturate(1.2);backdrop-filter:blur(14px) saturate(1.2);border-bottom:1px solid var(--rule)}
.nav .wrap{display:flex;align-items:center;gap:34px;height:64px}
.brand{font:650 1.4rem/1 var(--serif);letter-spacing:-.02em;color:var(--text);text-decoration:none}
.links{display:flex;gap:24px;flex:1}
.links a{color:var(--muted);text-decoration:none;font-weight:500;padding:22px 0 19px;border-bottom:2px solid transparent}
.links a:hover{color:var(--text)}
.links a[aria-current=page]{color:var(--sand);border-bottom-color:var(--sand)}
.navtools{display:flex;align-items:center;gap:10px;margin-left:auto}
.ticker{display:flex;align-items:center;gap:12px;font-weight:600}
.ticker .px{font-family:var(--serif);font-size:1.15rem}
.chip{display:inline-block;padding:.15em .7em;border:1.5px solid currentColor;font-weight:600;font-size:.85rem;border-radius:999px}
.chip.long{color:var(--buy)} .chip.short{color:var(--short)} .chip.hold{color:var(--hold)}

/* ---- presenter mode: bigger text, nav links out of the way, for a big screen ---- */
html[data-presenter="1"]{font-size:19px}
html[data-presenter="1"] .links{display:none}
html[data-presenter="1"] .lede{font-size:1.3rem}
html[data-presenter="1"] #presenter-toggle{border-color:var(--buy);color:var(--buy)}

/* ---- layout ---- */
main{padding:46px 0 30px}
.bento{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:18px;align-items:start}
.s3{grid-column:span 3}.s4{grid-column:span 4}.s5{grid-column:span 5}.s6{grid-column:span 6}
.s7{grid-column:span 7}.s8{grid-column:span 8}.s9{grid-column:span 9}.s12{grid-column:span 12}
.stack>*+*{margin-top:18px}
.card{background:var(--bark);border:1px solid var(--rule);border-radius:var(--radius);padding:22px;box-shadow:var(--shadow)}
.card.tight{padding:16px}
.card.offset{border:1px solid var(--rule);box-shadow:var(--shadow)}
.card.line{border-color:var(--sand-deep);border-width:1px}
.card.bare{background:transparent;border-color:transparent;padding:0;box-shadow:none}
.card h2,.card h3{margin-bottom:.6em}
.section-gap{margin-top:46px}
.lede{font-size:1.12rem;max-width:46ch;color:var(--text)}
.banner{border:1px solid var(--sand-deep);border-radius:var(--radius-sm);padding:10px 14px;margin-bottom:22px;color:var(--sand);background:color-mix(in srgb, var(--sand) 7%, var(--bark))}
.banner a{color:inherit;font-weight:700}
.banner.quiet{color:var(--muted);background:var(--bark2);border-color:var(--rule)}

/* ---- landing page ---- */
.hero-landing{max-width:62ch}
.eyebrow{color:var(--sand);font-weight:700;text-transform:uppercase;letter-spacing:.08em;font-size:.78rem;margin-bottom:.6em}
.hero-landing h1{font-size:clamp(1.9rem,4.4vw,2.9rem);margin-bottom:.35em}
.cond-mini{display:flex;align-items:center;gap:10px;padding:7px 0;border-bottom:1px solid var(--rule);font-weight:600;font-size:.92rem}
.cond-mini:last-of-type{border-bottom:0}
.card.cta{display:block;text-decoration:none;color:var(--text);transition:transform .12s,box-shadow .12s}
.card.cta:hover{transform:translateY(-2px);box-shadow:0 4px 12px rgba(16,24,40,.1)}
.card.cta h3{margin-bottom:.3em}
.card.cta.featured{background:var(--sand);color:#fff;border-color:var(--sand)}
.card.cta.featured .muted{color:#fff;opacity:.85}

/* ---- hero verdict ---- */
.verdict{font-family:var(--serif);font-weight:650;font-size:clamp(4.4rem,12vw,9rem);line-height:.88;letter-spacing:-.03em;margin:.1em 0 .18em;animation:rise .7s cubic-bezier(.2,.8,.2,1) both}
.verdict.long{color:var(--buy)} .verdict.short{color:var(--short)} .verdict.hold{color:var(--hold)}
@keyframes rise{from{clip-path:inset(0 0 100% 0);transform:translateY(.18em)}to{clip-path:inset(0 0 0 0);transform:none}}
.overlap{position:relative;z-index:2;margin-left:-34px;margin-top:64px}
.bignum{font-family:var(--serif);font-weight:650;font-size:2.4rem;letter-spacing:-.02em;line-height:1}
.sizebar{display:flex;height:22px;border:1px solid var(--rule);border-radius:999px;overflow:hidden;margin:12px 0 8px}
.sizebar .used{background:var(--sand)}
.sizebar .free{flex:1;background:var(--bark2)}
.pos{color:var(--buy)} .neg{color:var(--short)}

/* ---- conditions ---- */
.cond{border-top:1px solid var(--rule)}
.cond:last-child{border-bottom:1px solid var(--rule)}
.cond summary{list-style:none;cursor:pointer;display:flex;gap:14px;align-items:center;padding:13px 2px}
.cond summary::-webkit-details-marker{display:none}
.mark{flex:none;width:22px;height:22px;border:1.5px solid;display:inline-grid;place-items:center;font-size:.8rem;font-weight:700;border-radius:999px}
.mark.ok{color:var(--buy)} .mark.no{color:var(--short)}
.cond .ttl{font-weight:600;flex:1}
.cond .val{color:var(--muted);font-size:.84rem}
.cond .more{padding:0 2px 16px 38px;color:var(--muted);max-width:62ch}

/* ---- dense indicator list ---- */
dl.ind{display:grid;grid-template-columns:1fr 1fr;gap:0 26px;margin:0}
dl.ind div{display:flex;justify-content:space-between;gap:10px;padding:8px 0;border-bottom:1px solid var(--rule)}
dl.ind dt{color:var(--muted)} dl.ind dd{margin:0;font-weight:700}

/* ---- tables ---- */
table{border-collapse:collapse;width:100%}
th{text-align:left;color:var(--muted);font-weight:600;font-size:.84rem}
td,th{padding:9px 10px 9px 0;border-bottom:1px solid var(--rule);vertical-align:top}
.num{text-align:right}
/* ---- Proof page ---- */
.dot{display:inline-block;width:.75em;height:.75em;border-radius:50%;vertical-align:-.05em;margin-right:.25em;background:var(--hold)}
.dot.ok{background:var(--buy)} .dot.late{background:var(--short)}
.statgrid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:12px 0}
.statgrid.wide{grid-template-columns:repeat(4,minmax(0,1fr))}
.statgrid>div{background:var(--bark2);border-radius:var(--radius-sm);padding:12px;display:flex;flex-direction:column;gap:2px}
.statgrid b{font-size:1.35rem}
.row-between{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
table.trades{font-size:.82rem;white-space:nowrap}
table.trades tr.win td{background:color-mix(in srgb, var(--buy) 9%, transparent)}
table.trades tr.loss td{background:color-mix(in srgb, var(--short) 9%, transparent)}
table.trades tr.flat td{background:var(--bark2)}
table.trades tr.win td:first-child{box-shadow:inset 3px 0 0 var(--buy)}
table.trades tr.loss td:first-child{box-shadow:inset 3px 0 0 var(--short)}
table.trades tr.flat td:first-child{box-shadow:inset 3px 0 0 var(--hold)}
.why-row td{white-space:normal;background:var(--bark2)}
ul.filters{list-style:none;padding:0;margin:.4em 0;columns:2;font-size:.82rem}
ul.filters li.ok{color:var(--buy)} ul.filters li.no{color:var(--muted)}
pre.heartbeat{font-size:.72rem;background:var(--bark2);padding:10px;border-radius:var(--radius-sm);overflow-x:auto;max-height:280px}
@media (max-width:760px){.statgrid,.statgrid.wide{grid-template-columns:repeat(2,minmax(0,1fr))}}
.scroll{overflow-x:auto}

/* ---- buttons and inputs ---- */
.btn{font:600 .92rem var(--sans);background:var(--sand);color:#fff;border:1px solid var(--sand);border-radius:var(--radius-sm);padding:.65em 1.15em;cursor:pointer;box-shadow:none;transition:background .12s,box-shadow .12s;text-decoration:none;display:inline-block}
.btn:hover{background:color-mix(in srgb, var(--sand) 85%, black);box-shadow:var(--shadow)}
.btn:active{background:color-mix(in srgb, var(--sand) 75%, black)}
.btn.ghost{background:transparent;color:var(--sand);border-color:var(--rule)}
.btn.ghost:hover{background:var(--bark2);border-color:var(--sand)}
.btn.buy{background:var(--buy);border-color:var(--buy);color:#fff}
.btn.short{background:var(--short);border-color:var(--short);color:#fff}
.btn.small{padding:.4em .8em;font-size:.82rem}
.btn[disabled]{opacity:.4;cursor:not-allowed;transform:none}
input,select{font:500 .95rem var(--sans);background:var(--bark2);color:var(--text);border:1px solid var(--rule);border-radius:var(--radius-sm);padding:.6em .75em;width:100%}
input[type=range]{padding:0;accent-color:var(--sand)}
label{display:block;font-weight:600;margin:0 0 .35em}
.field{margin-bottom:16px}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.qty{display:flex}
.qty button{width:42px;border:1px solid var(--rule);background:var(--bark2);color:var(--sand);font-size:1.1rem;cursor:pointer;border-radius:var(--radius-sm)}
.qty input{text-align:center;border-left:0;border-right:0;border-radius:0}

/* ---- tabs ---- */
.tabs{display:flex;gap:30px;border-bottom:1px solid var(--rule);margin:26px 0 26px;flex-wrap:wrap}
.tabs button{background:none;border:0;color:var(--muted);font:600 1rem var(--sans);padding:.55em 0;border-bottom:2px solid transparent;margin-bottom:-1px;cursor:pointer}
.tabs button:hover{color:var(--text)}
.tabs button[aria-selected=true]{color:var(--sand);border-bottom-color:var(--sand)}

/* ---- hover definitions ---- */
abbr.term{text-decoration:underline dotted var(--muted);text-underline-offset:4px;cursor:help;position:relative}
abbr.term:hover::after,abbr.term:focus::after{content:attr(data-def);position:absolute;left:0;top:calc(100% + 8px);width:min(280px,72vw);padding:10px 12px;background:var(--bark);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);border:1px solid var(--rule);border-radius:var(--radius-sm);box-shadow:var(--shadow);color:var(--text);font:400 .82rem/1.45 var(--sans);z-index:60;text-decoration:none;font-style:normal;white-space:normal}

/* ---- toast ---- */
.toast{position:fixed;left:24px;bottom:84px;z-index:80;max-width:min(440px,86vw);background:var(--bark);border:1px solid var(--rule);border-radius:var(--radius-sm);padding:12px 16px;box-shadow:var(--shadow);animation:toast 6s ease forwards}
.toast.bad{border-color:var(--short)}
@keyframes toast{0%{transform:translateX(-120%)}8%,88%{transform:none;opacity:1}100%{transform:translateX(-30px);opacity:0;visibility:hidden}}

/* ---- learn ---- */
.toc{position:sticky;top:90px}
.toc a{display:block;color:var(--muted);text-decoration:none;padding:6px 0;border-bottom:1px solid var(--rule);font-weight:600}
.toc a:hover{color:var(--text)}
.lesson{padding:26px 0;border-top:1px solid var(--rule)}
.lesson p{max-width:64ch;line-height:1.7}
.patgrid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:16px}
.pat{grid-column:span 2;padding:16px}
.pat.big{grid-column:span 3}
.pat.wide{grid-column:span 6;display:flex;gap:22px;align-items:center}
.pat .tag{font-size:.78rem;font-weight:700;margin-left:6px}
.pat .tag.bull{color:var(--buy)} .pat .tag.bear{color:var(--short)} .pat .tag.neutral{color:var(--hold)}
.cs{width:100%;max-width:150px;height:auto;display:block;margin-bottom:10px}
.cs .wk{stroke-width:2}
.cs .wk.up{stroke:var(--buy)} .cs .wk.dn{stroke:var(--short)}
.cs .bd.up{fill:var(--buy)} .cs .bd.dn{fill:var(--short)}
.gl-item{padding:12px 0;border-bottom:1px solid var(--rule)}
.gl-item b{font-family:var(--serif);font-size:1.05rem}
.quiz-q{padding:20px 0;border-top:1px solid var(--rule)}
.quiz-q .opt{display:block;width:100%;text-align:left;background:var(--bark);border:1px solid var(--rule);color:var(--text);padding:.7em 1em;margin:8px 0;font:500 .95rem var(--sans);cursor:pointer;border-radius:var(--radius-sm)}
.quiz-q .opt:hover{background:var(--bark2)}
.quiz-q .opt.right{border-color:var(--buy);background:color-mix(in srgb, var(--buy) 12%, var(--bark))}
.quiz-q .opt.wrong{border-color:var(--short);background:color-mix(in srgb, var(--short) 12%, var(--bark))}
.quiz-q .why{color:var(--muted);margin-top:6px}

/* ---- practice replay ---- */
.vs{display:grid;grid-template-columns:1fr 1fr;gap:0}
.vs>div{padding:16px 18px}
.vs>div+div{border-left:1px solid var(--rule)}
.ev{padding:10px 0;border-bottom:1px solid var(--rule)}
.ev .who{font-weight:700}
.ev .who.algo{color:var(--focus)}
.done-banner{border:1px solid var(--sand-deep);border-radius:var(--radius);padding:16px 18px;background:color-mix(in srgb, var(--sand) 7%, var(--bark));box-shadow:var(--shadow)}
#rp-chart,#rp-eq,#chart{width:100%}

/* ---- footer + mobile tab bar ---- */
footer{border-top:1px solid var(--rule);padding:26px 0 40px;color:var(--muted);font-size:.85rem}
footer p{max-width:70ch}
footer .credit{margin-top:14px;padding-top:14px;border-top:1px solid var(--rule)}
footer .credit a{color:var(--sand)}
.tabbar{display:none}
@media (max-width:960px){
  .s3,.s4,.s5,.s6,.s7,.s8,.s9{grid-column:span 12}
  .overlap{margin-left:0;margin-top:0}
  .toc{position:static}
  .patgrid{grid-template-columns:repeat(2,minmax(0,1fr))}
  .pat,.pat.big{grid-column:span 1} .pat.wide{grid-column:span 2}
}
@media (max-width:760px){
  .wrap{padding:0 18px}
  .links{display:none}
  .nav .wrap{height:56px;justify-content:space-between}
  #presenter-toggle{display:none}
  main{padding-top:28px}
  dl.ind{grid-template-columns:1fr}
  .vs{grid-template-columns:1fr} .vs>div+div{border-left:0;border-top:1px solid var(--rule)}
  .tabbar{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:50;background:color-mix(in srgb, var(--ink) 90%, transparent);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);border-top:1px solid var(--rule);padding-bottom:env(safe-area-inset-bottom)}
  .tabbar a{flex:1;text-align:center;padding:13px 2px 12px;color:var(--muted);text-decoration:none;font-size:.78rem;font-weight:700;border-top:3px solid transparent}
  .tabbar a[aria-current=page]{color:var(--text);border-top-color:var(--sand)}
  .toast{bottom:80px;left:12px}
}
@media (max-width:420px){
  .ticker{display:none}
}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:18px}
.scroll{overflow-x:auto;max-width:100%}
main,.bento>*{min-width:0}
@media (max-width:960px){.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:760px){.bignum{font-size:1.7rem}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;scroll-behavior:auto!important}}
"""

JS_COMMON = r"""
const NA = (function(){
  // Two chart palettes so Plotly (which needs real colour strings, not CSS variables) still
  // looks right in dark mode. isDark() is read once per page load, when each chart is drawn.
  const LIGHT = {ink:'#ffffff', bark:'#ffffff', rule:'#e4e8ef', text:'#1a2129', muted:'#4b5768', sand:'#3772c4',
                 buy:'#128a5e', short:'#d33034', hold:'#4b5768', saffron:'#e8a33d'};
  const DARK = {ink:'#0d1117', bark:'#151b23', rule:'#2b333e', text:'#eef2f7', muted:'#99a3b1', sand:'#5b9df5',
                buy:'#39d98a', short:'#ff6b6b', hold:'#99a3b1', saffron:'#f0b94d'};
  function isDark(){
    const t = document.documentElement.getAttribute('data-theme');
    if (t === 'dark') return true;
    if (t === 'light') return false;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
  function pal(){ return isDark() ? DARK : LIGHT; }
  const C = pal();   // read once at page load; a toggle mid-session needs a refresh to recolour charts
  function layout(extra){
    return Object.assign({
      paper_bgcolor:'rgba(0,0,0,0)', plot_bgcolor:'rgba(0,0,0,0)',
      font:{family:'system-ui, sans-serif', color:C.text, size:12},
      margin:{l:30, r:58, t:12, b:42},
      xaxis:{gridcolor:C.rule, zeroline:false, showline:false, rangeslider:{visible:false}, type:'category', nticks:7, tickangle:0},
      yaxis:{gridcolor:C.rule, zeroline:false, side:'right'},
      legend:{orientation:'h', y:1.1, x:0, bgcolor:'rgba(0,0,0,0)'},
      hoverlabel:{bgcolor:C.bark, bordercolor:C.sand, font:{color:C.text}}
    }, extra || {});
  }
  function candleTraces(b){
    return [
      {type:'candlestick', x:b.x, open:b.o, high:b.h, low:b.l, close:b.c, name:'NIFTY 50 hourly',
       increasing:{line:{color:C.buy}, fillcolor:C.buy}, decreasing:{line:{color:C.short}, fillcolor:C.short}},
      {type:'scatter', mode:'lines', x:b.x, y:b.ma20, name:'MA20 (fast)', line:{color:C.sand, width:1.6}, hoverinfo:'skip'},
      {type:'scatter', mode:'lines', x:b.x, y:b.ma100, name:'MA100 (medium)', line:{color:C.saffron, width:1.6, dash:'dot'}, hoverinfo:'skip'}
    ];
  }
  function plot(div, traces, extraLayout){
    Plotly.react(div, traces, layout(extraLayout), {displayModeBar:false, responsive:true});
  }
  function toast(msg, ok){
    const t = document.createElement('div');
    t.className = 'toast' + (ok === false ? ' bad' : '');
    t.setAttribute('role', 'status');
    t.textContent = msg;
    document.body.appendChild(t);
    setTimeout(function(){ t.remove(); }, 6200);
  }
  function tabs(root){
    const btns = root.querySelectorAll('[role=tab]');
    function show(id){
      btns.forEach(function(b){ b.setAttribute('aria-selected', String(b.dataset.tab === id)); });
      document.querySelectorAll('[data-panel]').forEach(function(p){ p.hidden = p.dataset.panel !== id; });
      if (history.replaceState) history.replaceState(null, '', '#' + id);
      window.dispatchEvent(new Event('resize'));
    }
    btns.forEach(function(b){ b.addEventListener('click', function(){ show(b.dataset.tab); }); });
    const want = location.hash.replace('#', '');
    show(Array.from(btns).some(function(b){ return b.dataset.tab === want; }) ? want : btns[0].dataset.tab);
  }
  return {C:C, layout:layout, candleTraces:candleTraces, plot:plot, toast:toast, tabs:tabs};
})();
document.addEventListener('DOMContentLoaded', function(){
  const p = new URLSearchParams(location.search);
  if (p.get('msg')) NA.toast(p.get('msg'), p.get('ok') !== '0');
  if (p.get('msg') && history.replaceState) history.replaceState(null, '', location.pathname + location.hash);

  // Dark/light toggle: saved to localStorage so it's remembered on the next visit.
  const html = document.documentElement;
  const themeBtn = document.getElementById('theme-toggle');
  function isDarkNow(){
    const t = html.getAttribute('data-theme');
    if (t === 'dark') return true;
    if (t === 'light') return false;
    return window.matchMedia('(prefers-color-scheme: dark)').matches;
  }
  function syncThemeLabel(){
    themeBtn.textContent = isDarkNow() ? 'Light' : 'Dark';
  }
  if (themeBtn){
    syncThemeLabel();
    themeBtn.addEventListener('click', function(){
      const next = isDarkNow() ? 'light' : 'dark';
      html.setAttribute('data-theme', next);
      localStorage.setItem('na-theme', next);
      syncThemeLabel();
    });
  }

  // Presenter mode toggle: bigger text and no nav clutter, for showing on a big screen.
  const presenterBtn = document.getElementById('presenter-toggle');
  if (presenterBtn) presenterBtn.addEventListener('click', function(){
    const on = html.getAttribute('data-presenter') === '1';
    if (on){ html.removeAttribute('data-presenter'); localStorage.removeItem('na-presenter'); }
    else { html.setAttribute('data-presenter', '1'); localStorage.setItem('na-presenter', '1'); }
  });
});
"""

JS_REPLAY = r"""
(function(){
  const root = document.getElementById('replay');
  if (!root) return;
  const $ = function(id){ return document.getElementById(id); };
  const C = NA.C;
  let S = null;
  const money = function(n){ return '₹' + Number(n).toLocaleString('en-IN', {maximumFractionDigits:0}); };
  const pct = function(n){ return (n >= 0 ? '+' : '') + Number(n).toFixed(2) + '%'; };
  const cls = function(n){ return n >= 0 ? 'pos' : 'neg'; };
  const esc = function(s){ const d = document.createElement('div'); d.textContent = String(s); return d.innerHTML; };

  async function post(url, body){
    const r = await fetch(url, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body || {})});
    return r.json();
  }
  async function load(){
    const r = await fetch('/api/replay/state');
    S = await r.json();
    draw();
  }
  function account(el, a, who){
    const p = a.position;
    el.innerHTML =
      '<h3>' + who + '</h3>' +
      '<div class="bignum">' + money(a.portfolio_value) + '</div>' +
      '<p class="' + cls(a.total_pnl) + '"><b>' + pct(a.total_return) + '</b> (' + money(a.total_pnl) + ')</p>' +
      '<p class="muted small">Closed trades: ' + a.closed_trades + '. Win rate: ' + a.win_rate + '%</p>' +
      '<p class="small">' + (p ? 'Open: <b>' + p.direction + '</b> ' + money(p.invested) + ' (' + p.alloc_pct + '% of capital), now ' +
        '<span class="' + cls(a.unrealised_pnl) + '">' + money(a.unrealised_pnl) + '</span>' : 'No open position.') + '</p>';
  }
  function tradeRows(list){
    if (!list.length) return '<tr><td class="muted" colspan="4">No trades yet.</td></tr>';
    return list.map(function(t){
      return '<tr><td>' + esc(t.type) + '</td><td>' + esc(t.direction) + '</td><td class="num">' + Number(t.type === 'OPEN' ? t.entry_price : t.exit_price).toLocaleString('en-IN') +
             '</td><td class="num ' + (t.pnl == null ? '' : cls(t.pnl)) + '">' + (t.pnl == null ? '' : money(t.pnl)) + '</td></tr>';
    }).join('');
  }
  function draw(){
    const empty = $('rp-empty'), live = $('rp-live');
    if (!S || !S.active){ empty.hidden = false; live.hidden = true; return; }
    empty.hidden = true; live.hidden = false;
    $('rp-progress').textContent = 'Hour ' + S.step + ' of ' + S.steps;
    $('rp-msg').textContent = S.message || '';
    const b = S.bars;
    // chart with markers
    const traces = NA.candleTraces(b);
    const groups = {};
    S.events.forEach(function(e){
      const key = e.who + ':' + e.type + ':' + e.direction;
      (groups[key] = groups[key] || {e:e, x:[], y:[]});
      groups[key].x.push(b.x[e.bar]); groups[key].y.push(e.price);
    });
    Object.keys(groups).forEach(function(k){
      const g = groups[k], e = g.e;
      const symbol = e.type === 'CLOSE' ? 'x' : (e.direction === 'LONG' ? 'triangle-up' : 'triangle-down');
      traces.push({type:'scatter', mode:'markers', x:g.x, y:g.y, hoverinfo:'skip',
        name: (e.who === 'you' ? 'You' : 'Algorithm') + ' ' + (e.type === 'CLOSE' ? 'exit' : e.direction.toLowerCase()),
        marker:{symbol:symbol, size:13, color: e.who === 'you' ? C.text : C.saffron, line:{color:C.ink, width:1.5}}});
    });
    NA.plot('rp-chart', traces, {height:420});
    // scoreboard
    account($('rp-you'), S.you, 'You');
    account($('rp-algo'), S.algo, 'Algorithm');
    $('rp-you-trades').innerHTML = tradeRows(S.you_trades);
    $('rp-algo-trades').innerHTML = tradeRows(S.algo_trades);
    // what the algorithm sees right now
    const a = S.analysis;
    $('rp-signal').className = 'chip ' + a.css;
    $('rp-signal').textContent = a.label;
    $('rp-strength').textContent = a.strength ? ('strength ' + a.strength + '/100, would use ' + a.alloc_pct + '% of capital') : 'no trade signal right now';
    $('rp-conds').innerHTML = a.conditions.map(function(c){
      return '<div class="cond"><details><summary><span class="mark ' + (c.ok ? 'ok' : 'no') + '">' + (c.ok ? '✓' : '✗') + '</span>' +
             '<span class="ttl">' + esc(c.title) + '</span></summary><div class="more">' + esc(c.value) + '. ' + esc(c.plain) + '</div></details></div>';
    }).join('');
    // algorithm decisions
    const algoEvents = S.events.filter(function(e){ return e.who === 'algo'; }).reverse();
    $('rp-events').innerHTML = algoEvents.length ? algoEvents.map(function(e){
      return '<div class="ev"><span class="who algo">Hour ' + (e.bar - S.hist_n) + '</span> ' + esc(e.type === 'OPEN' ? 'Opened ' + e.direction.toLowerCase() : 'Closed ' + e.direction.toLowerCase()) +
             ' at ' + Number(e.price).toLocaleString('en-IN') + (e.pnl != null ? ' (' + money(e.pnl) + ')' : '') + '<div class="muted small">' + esc(e.why || '') + '</div></div>';
    }).join('') : '<p class="muted">The algorithm has not traded yet. It waits until all its conditions line up.</p>';
    // equity chart
    const xs = S.eq_you.map(function(_, i){ return i; });
    Plotly.react('rp-eq', [
      {type:'scatter', mode:'lines', x:xs, y:S.eq_you, name:'You', line:{color:C.text, width:2.2}},
      {type:'scatter', mode:'lines', x:xs, y:S.eq_algo, name:'Algorithm', line:{color:C.saffron, width:2.2}}
    ], NA.layout({height:240, xaxis:{gridcolor:C.rule, zeroline:false, title:{text:'Hours played'}}}), {displayModeBar:false, responsive:true});
    // controls
    const done = S.done;
    root.querySelectorAll('[data-n],[data-act]').forEach(function(btn){ btn.disabled = done; });
    $('rp-end').hidden = !done;
    if (done){
      $('rp-verdict').textContent = S.verdict;
      $('rp-reveal').textContent = 'This stretch of the market was ' + S.reveal + '.';
    }
  }
  root.addEventListener('click', async function(ev){
    const t = ev.target.closest('button'); if (!t) return;
    if (t.id === 'rp-new' || t.id === 'rp-new2'){
      t.disabled = true;
      S = await post('/api/replay/new');
      t.disabled = false; draw();
      if (S && S.error) NA.toast(S.error, false);
    } else if (t.dataset.n){
      S = await post('/api/replay/step', {n:Number(t.dataset.n)}); draw();
    } else if (t.dataset.act){
      const r = await post('/api/replay/act', {action:t.dataset.act, pct:Number($('rp-pct').value)});
      S = r.state; draw(); NA.toast(r.message, r.ok);
    }
  });
  $('rp-pct').addEventListener('input', function(){ $('rp-pct-out').textContent = this.value + '%'; });
  load();
})();
"""

JS_PRACTICE = r"""
(function(){
  const form = document.getElementById('buyform'); if (!form) return;
  const sel = document.getElementById('b-name'), qty = document.getElementById('b-qty'), tot = document.getElementById('b-total'), px = document.getElementById('b-price');
  const P = window.PRICES, CASH = window.CASH, FEE = 1.0003;
  function upd(){
    const price = P[sel.value] || 0, q = Math.max(0, parseInt(qty.value || '0', 10));
    px.textContent = '₹' + price.toLocaleString('en-IN', {minimumFractionDigits:2});
    tot.textContent = '₹' + (price * q * FEE).toLocaleString('en-IN', {maximumFractionDigits:2});
  }
  document.getElementById('b-minus').onclick = function(){ qty.value = Math.max(1, (parseInt(qty.value || '1', 10)) - 1); upd(); };
  document.getElementById('b-plus').onclick = function(){ qty.value = (parseInt(qty.value || '0', 10)) + 1; upd(); };
  document.getElementById('b-max').onclick = function(){ qty.value = Math.max(1, Math.floor(CASH / ((P[sel.value] || 1) * FEE))); upd(); };
  sel.onchange = qty.oninput = upd; upd();
})();
"""

JS_LEARN = r"""
(function(){
  const q = document.getElementById('gl-search');
  if (q) q.addEventListener('input', function(){
    const v = q.value.trim().toLowerCase();
    document.querySelectorAll('.gl-item').forEach(function(el){ el.hidden = v && el.textContent.toLowerCase().indexOf(v) < 0; });
  });
  const quiz = document.getElementById('quiz-box'); if (!quiz) return;
  let score = 0, answered = 0; const total = quiz.querySelectorAll('.quiz-q').length;
  quiz.addEventListener('click', function(e){
    const b = e.target.closest('.opt'); if (!b || b.disabled) return;
    const box = b.closest('.quiz-q'), right = Number(box.dataset.answer);
    box.querySelectorAll('.opt').forEach(function(o, i){ o.disabled = true; if (i === right) o.classList.add('right'); });
    if (Number(b.dataset.i) === right) score++; else b.classList.add('wrong');
    box.querySelector('.why').hidden = false; answered++;
    if (answered === total){
      const r = document.getElementById('quiz-result'); r.hidden = false;
      r.textContent = 'You scored ' + score + ' out of ' + total + '. ' + (score >= 8 ? 'Strong grasp of the basics.' : score >= 5 ? 'Good start. Re-read the lessons you missed.' : 'Worth another pass through the lessons, then try again.');
    }
  });
  const again = document.getElementById('quiz-again'); if (again) again.onclick = function(){ location.reload(); };
})();
"""
