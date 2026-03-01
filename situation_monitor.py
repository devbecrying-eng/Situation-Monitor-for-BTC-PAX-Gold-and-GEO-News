"""
SITUATION MONITOR
=================
ROW 1  — Animated cyber-eye header (centered)
ROW 2  — BTC chart (left) | PAXG chart (right)         [side-by-side]
ROW 3  — BTC signals/levels/setups (left) | PAXG same (right)
ROW 4  — Unified score + Geo map + zones (left) | News + Outlook + F&G + OB (right)
"""

import streamlit as st
import streamlit.components.v1 as components
import ccxt
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import requests

try:
    import feedparser
    HAS_FEEDPARSER = True
except ImportError:
    HAS_FEEDPARSER = False

try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    vader = SentimentIntensityAnalyzer()
    HAS_VADER = True
except ImportError:
    HAS_VADER = False

try:
    import folium
    from streamlit_folium import st_folium
    HAS_FOLIUM = True
except ImportError:
    HAS_FOLIUM = False

st.set_page_config(
    page_title="SITUATION MONITOR",
    page_icon="◎",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ═════════════════════════════════════════════════════════════════════════════
#  CSS  —  high-contrast palette: near-white on true-black, teal + amber + coral
# ═════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Rajdhani:wght@400;500;600;700&family=Share+Tech+Mono&family=Exo+2:wght@400;700;900&display=swap');

:root {
    --bg:      #07070c;
    --s1:      #0c0c14;
    --s2:      #101018;
    --b1:      #181a2a;
    --b2:      #1e2235;
    --b3:      #2a3050;
    /* PRIMARY — teal dominates the entire UI */
    --teal:    #1de9d8;
    --tealg:   rgba(29,233,216,0.14);
    --teal2:   rgba(29,233,216,0.06);
    /* secondary accents */
    --amber:   #ffb340;
    --amberg:  rgba(255,179,64,0.14);
    --coral:   #ff4466;
    --coralg:  rgba(255,68,102,0.14);
    --gold:    #f0d060;
    --goldg:   rgba(240,208,96,0.14);
    /* text — high contrast */
    --t1:      #e8eeff;
    --t2:      #7a90c0;
    --t3:      #3a4868;
    --t4:      #202840;
    --eye:     #1de9d8;
}

*, *::before, *::after { box-sizing: border-box; }

html, body, [data-testid="stAppViewContainer"] {
    background: var(--bg) !important;
    font-family: 'Rajdhani', sans-serif;
    color: var(--t1);
    overflow-x: hidden;
}

/* subtle corner glows — teal primary */
[data-testid="stAppViewContainer"]::before {
    content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 0;
    background:
        radial-gradient(ellipse 90% 45% at 50% -5%,  rgba(29,233,216,0.07) 0%, transparent 65%),
        radial-gradient(ellipse 50% 35% at  0% 100%, rgba(29,233,216,0.04) 0%, transparent 60%),
        radial-gradient(ellipse 50% 35% at 100% 80%, rgba(255,68,102,0.025) 0%, transparent 60%);
    animation: bgPulse 20s ease-in-out infinite alternate;
}
@keyframes bgPulse { 0%{opacity:1;} 100%{opacity:0.5;} }

/* scanlines */
[data-testid="stAppViewContainer"]::after {
    content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 0;
    background: repeating-linear-gradient(0deg, transparent, transparent 3px,
        rgba(0,0,0,0.03) 3px, rgba(0,0,0,0.03) 4px);
}

[data-testid="stHeader"],[data-testid="stToolbar"] { display:none !important; }
#MainMenu, footer { visibility:hidden; }
.block-container { padding:0.5rem 0.65rem !important; max-width:100% !important; position:relative; z-index:1; }

/* ═══════════════════════════════════
   EYE LOGO — rendered in components.html iframe, no CSS needed here
   ═══════════════════════════════════ */

/* Collapse the iframe padding Streamlit adds around components */
iframe[title="components.v1.html"] {
    display: block !important;
    margin: 0 auto !important;
}

/* ── Live pill (used inside component, kept for reference) ── */
.livepill {
    display: inline-flex; align-items: center; gap: 0.22rem;
    padding: 0.06rem 0.36rem; border-radius: 2px;
    border: 1px solid rgba(29,233,216,0.3); background: rgba(29,233,216,0.07);
    font-size: 0.47rem; color: var(--teal); letter-spacing: 0.1em;
}
.ldot {
    width: 5px; height: 5px; border-radius: 50%;
    background: var(--teal); box-shadow: 0 0 6px var(--tealg);
    animation: ldBlink 1.4s ease-in-out infinite;
}
@keyframes ldBlink { 0%,100%{opacity:1;} 50%{opacity:0.06;} }

/* ── Ticker ── */
.ticker-wrap {
    overflow: hidden; white-space: nowrap;
    background: rgba(0,0,0,0.6);
    border-top: 1px solid var(--b2); border-bottom: 1px solid var(--b2);
    padding: 0.14rem 0; margin-bottom: 0.42rem;
    font-family: 'Share Tech Mono', monospace; font-size: 0.54rem; letter-spacing: 0.05em;
}
.ticker-inner { display: inline-block; animation: tickR 42s linear infinite; }
@keyframes tickR { 0%{transform:translateX(0);} 100%{transform:translateX(-50%);} }
.tsep { color: var(--b3); }

/* ── Section label — teal accent bar by default ── */
.sec {
    font-family: 'Share Tech Mono', monospace; font-size: 0.5rem;
    letter-spacing: 0.18em; text-transform: uppercase; color: var(--t2);
    display: flex; align-items: center; gap: 0.36rem;
    margin-bottom: 0.35rem; padding: 0.18rem 0;
}
.sec::before {
    content: ''; width: 3px; height: 11px; flex-shrink: 0; border-radius: 1px;
    background: var(--teal); box-shadow: 0 0 8px var(--tealg);
}
.sec.sa::before { background: var(--amber); box-shadow: 0 0 7px var(--amberg); }
.sec.sg::before { background: var(--gold);  box-shadow: 0 0 7px var(--goldg); }
.sec.sc::before { background: var(--coral); box-shadow: 0 0 7px var(--coralg); }
.sec::after { content:''; flex:1; height:1px; background:linear-gradient(90deg,var(--b3),transparent); }

/* ── Price hero ── */
.price-hero {
    padding: 0.38rem 0.28rem 0.38rem 0.6rem;
    border-left: 2px solid var(--amber);
    background: linear-gradient(90deg, rgba(255,179,64,0.05), transparent);
    margin-bottom: 0.38rem;
}
.price-hero.gh {
    border-left-color: var(--gold);
    background: linear-gradient(90deg, rgba(240,208,96,0.05), transparent);
}
.ph-label { font-family:'Share Tech Mono',monospace; font-size:0.47rem; letter-spacing:0.15em; text-transform:uppercase; color:var(--t3); margin-bottom:0.05rem; }
.ph-price { font-family:'Exo 2',sans-serif; font-size:1.6rem; font-weight:900; line-height:1; }
.ph-meta  { font-family:'Share Tech Mono',monospace; font-size:0.56rem; color:var(--t2); margin-top:0.09rem; }
.ph-ex    { font-family:'Share Tech Mono',monospace; font-size:0.46rem; color:var(--t3); margin-top:0.04rem; }

/* ── Signal rows ── */
.sig-row {
    display:flex; justify-content:space-between; align-items:center;
    padding:0.24rem 0.4rem; border-radius:2px; margin-bottom:0.09rem;
    font-family:'Share Tech Mono',monospace; font-size:0.59rem;
    background: rgba(255,255,255,0.022); border-left:2px solid transparent;
    transition: all 0.15s;
}
.sig-row:hover { background:rgba(255,255,255,0.042); transform:translateX(2px); }
.sb { border-color:var(--teal); }
.sr { border-color:var(--coral); }
.sn { border-color:var(--amber); }
.sg { border-color:var(--gold); }
.sig-nm  { color: var(--t2); }
.sig-val { color: var(--t3); font-size:0.53rem; margin-left:0.22rem; }
.vb { color:var(--teal);  font-weight:700; }
.vr { color:var(--coral); font-weight:700; }
.vn { color:var(--amber); font-weight:700; }
.vg { color:var(--gold);  font-weight:700; }

/* ── Level rows ── */
.lrow {
    display:flex; justify-content:space-between; align-items:center;
    padding:0.22rem 0.4rem; border-radius:2px; margin-bottom:0.08rem;
    font-family:'Share Tech Mono',monospace; font-size:0.58rem;
    background:rgba(255,255,255,0.02); border-left:2px solid; transition:all 0.15s;
}
.lrow:hover { transform:translateX(2px); }
.ls { border-color:var(--teal); }
.lr { border-color:var(--coral); }
.ln  { color:var(--t3); font-size:0.52rem; }
.lps { color:var(--teal);  font-weight:700; }
.lpr { color:var(--coral); font-weight:700; }

/* ── Setup boxes ── */
.setup {
    border-radius:3px; padding:0.5rem 0.65rem; margin-bottom:0.3rem;
    font-family:'Share Tech Mono',monospace; font-size:0.57rem; border-left:2px solid;
}
.setup-l { background:rgba(29,233,216,0.035); border-color:var(--teal); }
.setup-s { background:rgba(255,68,102,0.035); border-color:var(--coral); }
.setup-hdr { display:flex; justify-content:space-between; margin-bottom:0.32rem; align-items:center; }
.stag-l { color:var(--teal);  font-weight:700; font-size:0.62rem; letter-spacing:0.08em; }
.stag-s { color:var(--coral); font-weight:700; font-size:0.62rem; letter-spacing:0.08em; }
.snote  { color:var(--t4); font-size:0.48rem; }
.sgrid  { display:grid; grid-template-columns:auto 1fr; gap:0.08rem 0.58rem; }
.sgl { color:var(--t3); }
.sgv { color:var(--t1); font-weight:600; }
.sgtp{ color:var(--teal); }
.sgrr{ color:var(--amber); }

/* ── SFP rows ── */
.sfp-row {
    display:flex; justify-content:space-between; align-items:center;
    padding:0.2rem 0.4rem; border-radius:2px; margin-bottom:0.08rem;
    font-family:'Share Tech Mono',monospace; font-size:0.56rem;
    background:rgba(255,255,255,0.018); transition:all 0.15s;
}
.sfp-row:hover { transform:translateX(2px); }
.sfb { color:var(--teal);  font-weight:700; }
.sfr { color:var(--coral); font-weight:700; }
.sfp { color:var(--t3); }

/* ── Unified score card ── */
.uscore {
    background: linear-gradient(135deg, var(--s1), var(--s2));
    border:1px solid var(--b2); border-radius:3px;
    padding:0.48rem 0.7rem; margin-bottom:0.4rem;
    display:flex; align-items:center; gap:0.7rem;
    position:relative; overflow:hidden;
}
.uscore::before {
    content:''; position:absolute; top:0; left:0; right:0; height:1px;
    background:linear-gradient(90deg, transparent, var(--teal), transparent);
}
.uscore-label { font-family:'Share Tech Mono',monospace; font-size:0.46rem; letter-spacing:0.15em; color:var(--t3); }
.uscore-tag   { font-family:'Share Tech Mono',monospace; font-size:0.56rem; font-weight:700; letter-spacing:0.07em; padding:0.07rem 0.3rem; border-radius:2px; }
.ugrid { display:grid; grid-template-columns:repeat(3,1fr); gap:0.2rem; margin-left:auto; }
.uc { text-align:center; font-family:'Share Tech Mono',monospace; font-size:0.47rem; color:var(--t3); }
.uc span { display:block; font-size:0.62rem; font-weight:700; }

/* ── Geo map ── */
.geo-wrap {
    border:1px solid var(--b2); border-radius:3px; overflow:hidden;
    box-shadow: inset 0 0 35px rgba(0,0,0,0.6), 0 0 16px rgba(255,68,102,0.04);
}

/* ── Geo event legend ── */
.geo-ev {
    display:flex; align-items:flex-start; gap:0.3rem;
    padding:0.21rem 0.34rem; border-radius:2px; margin-bottom:0.12rem;
    font-family:'Share Tech Mono',monospace; font-size:0.5rem;
    background:rgba(255,255,255,0.016); border-left:2px solid; line-height:1.35; transition:all 0.15s;
}
.geo-ev:hover { transform:translateX(2px); background:rgba(255,255,255,0.03); }
.geo-ev strong { display:block; font-size:0.52rem; margin-bottom:0.02rem; }
.geo-ev span   { color:var(--t3); }

/* ── News cards ── */
.nc {
    background:rgba(255,255,255,0.022); border:1px solid var(--b1);
    border-radius:2px; padding:0.4rem 0.55rem; margin-bottom:0.22rem;
    border-left:2px solid var(--t4); transition:all 0.17s; cursor:pointer;
}
.nc:hover { border-left-color:var(--teal); background:rgba(255,255,255,0.038); transform:translateX(3px); }
.nc.bull  { border-left-color:var(--teal); }
.nc.bear  { border-left-color:var(--coral); }
.nc.warn  { border-left-color:var(--amber); }
.nc-hdr {
    display:flex; justify-content:space-between; align-items:center;
    font-family:'Share Tech Mono',monospace; font-size:0.47rem; color:var(--t3);
    letter-spacing:0.07em; margin-bottom:0.1rem;
}
.nc-title { font-family:'Rajdhani',sans-serif; font-weight:600; font-size:0.72rem; color:var(--t1); line-height:1.3; }
.ns-b { color:var(--teal); }
.ns-r { color:var(--coral); }
.ns-n { color:var(--amber); }

/* ── Scenario ── */
.scenario {
    border-radius:2px; padding:0.4rem 0.55rem; margin-bottom:0.22rem;
    font-family:'Share Tech Mono',monospace; font-size:0.57rem;
    line-height:1.65; border-left:2px solid; transition:all 0.17s;
}
.scenario:hover { transform:translateX(3px); }
.sc-b { background:rgba(29,233,216,0.035); border-color:var(--teal); }
.sc-r { background:rgba(255,68,102,0.035); border-color:var(--coral); }
.sc-t { font-size:0.61rem; font-weight:700; margin-bottom:0.1rem; letter-spacing:0.05em; }
.sc-b .sc-t { color:var(--teal); }
.sc-r .sc-t { color:var(--coral); }
.sc-x { color:var(--t2); }

/* ── Divider ── */
.gl { border:none; height:1px; margin:0.35rem 0; background:linear-gradient(90deg,transparent,var(--b3),transparent); }

/* ── Stat row ── */
.stat-row {
    display:flex; justify-content:space-between;
    font-family:'Share Tech Mono',monospace; font-size:0.56rem;
    padding:0.14rem 0.34rem; border-radius:2px; margin-bottom:0.07rem;
    background:rgba(255,255,255,0.018);
}
.stat-l    { color:var(--t3); }
.stat-bull { color:var(--teal);  font-weight:700; }
.stat-bear { color:var(--coral); font-weight:700; }
.stat-neu  { color:var(--amber); font-weight:700; }

/* ── Buttons — teal on hover ── */
.stButton > button {
    background:var(--s1) !important; border:1px solid var(--b3) !important;
    color:var(--t2) !important; font-family:'Share Tech Mono',monospace !important;
    font-size:0.58rem !important; border-radius:2px !important;
    padding:0.25rem 0.78rem !important; letter-spacing:0.07em !important;
    text-transform:uppercase !important; transition:all 0.2s !important;
}
.stButton > button:hover {
    border-color:var(--teal) !important; color:var(--teal) !important;
    box-shadow:0 0 14px var(--tealg), inset 0 0 8px rgba(29,233,216,0.05) !important;
    transform:translateY(-1px) !important;
}

/* ── Selects — teal focus ring ── */
div[data-baseweb="select"] > div {
    background:var(--s1) !important; border-color:var(--b3) !important;
    font-family:'Share Tech Mono',monospace !important; font-size:0.63rem !important;
    color:var(--t1) !important; border-radius:2px !important;
}
div[data-baseweb="select"] > div:focus-within {
    border-color:var(--teal) !important; box-shadow:0 0 8px var(--tealg) !important;
}

/* ── Tabs — teal active with glow ── */
[data-testid="stTabs"] button {
    font-family:'Share Tech Mono',monospace !important; font-size:0.54rem !important;
    letter-spacing:0.1em !important; text-transform:uppercase !important;
    color:var(--t3) !important; padding:0.16rem 0.5rem !important;
    transition:color 0.15s !important;
}
[data-testid="stTabs"] button:hover { color:var(--t2) !important; }
[data-testid="stTabs"] button[aria-selected="true"] {
    color:var(--teal) !important; border-bottom:2px solid var(--teal) !important;
    text-shadow:0 0 10px rgba(29,233,216,0.35) !important;
}

/* ── Columns ── */
[data-testid="column"] { padding:0 0.2rem !important; }
</style>
""", unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
#  CONSTANTS
# ═════════════════════════════════════════════════════════════════════════════
EX_COLORS = {
    "Binance":"#F0B90B", "Kraken":"#9B8FFF",
    "Coinbase":"#4A9EFF", "Bybit":"#F7A600",
}
GEO_EVENTS = [
    {"lat":31.5,"lon":34.5, "label":"Gaza / S. Israel",    "intensity":"high",   "desc":"Active military ops."},
    {"lat":33.5,"lon":35.5, "label":"Lebanon / Hezbollah", "intensity":"high",   "desc":"Cross-border missile fire."},
    {"lat":32.0,"lon":53.0, "label":"Iran — Proxies",      "intensity":"high",   "desc":"Drone/missile threats active."},
    {"lat":15.5,"lon":42.5, "label":"Red Sea / Houthis",   "intensity":"high",   "desc":"Shipping attacks ongoing."},
    {"lat":48.0,"lon":37.0, "label":"Eastern Ukraine",     "intensity":"high",   "desc":"Active frontline."},
    {"lat":50.4,"lon":30.5, "label":"Kyiv",                "intensity":"medium", "desc":"Drone/missile strikes."},
    {"lat":55.7,"lon":37.6, "label":"Moscow",              "intensity":"medium", "desc":"War decisions + sanctions."},
    {"lat":36.2,"lon":37.2, "label":"N. Syria",            "intensity":"medium", "desc":"Multi-party conflict."},
    {"lat":24.7,"lon":46.7, "label":"Riyadh — OPEC+",      "intensity":"low",    "desc":"Oil production decisions."},
    {"lat":25.2,"lon":55.3, "label":"Strait of Hormuz",    "intensity":"medium", "desc":"Iranian naval provocations."},
    {"lat":12.8,"lon":45.0, "label":"Gulf of Aden",        "intensity":"high",   "desc":"Houthi attack zone."},
    {"lat":40.7,"lon":-74.0,"label":"New York — Fed",      "intensity":"medium", "desc":"Fed/Treasury macro driver."},
    {"lat":38.9,"lon":-77.0,"label":"Washington DC",       "intensity":"medium", "desc":"Crypto regulation."},
]
INTENSITY_COL = {"high":"#ff4466","medium":"#ffb340","low":"#f0d060","political":"#9B8FFF"}

NEWS_FEEDS = [
    ("Reuters Markets",    "https://feeds.reuters.com/reuters/businessNews"),
    ("Reuters World",      "https://feeds.reuters.com/Reuters/worldNews"),
    ("AP Top News",        "https://rsshub.app/apnews/topics/ap-top-news"),
    ("CoinDesk",           "https://www.coindesk.com/arc/outboundfeeds/rss/"),
    ("CoinTelegraph",      "https://cointelegraph.com/rss"),
    ("MarketWatch Crypto", "https://feeds.content.dowjones.io/public/rss/mw_crypto"),
    ("Investing.com",      "https://www.investing.com/rss/news_301.rss"),
]
BTC_KW  = ["bitcoin","btc","crypto","etf","fed","inflation","cpi","fomc","dollar","treasury","sec","regulation","halving","institutional"]
GOLD_KW = ["gold","xau","silver","commodity","safe haven","bullion","powell","federal reserve","precious","paxg"]
GEO_KW  = ["war","conflict","strike","attack","missile","military","ceasefire","sanction","iran","russia","ukraine","israel","gaza","hamas","hezbollah","middle east","nato"]
BEAR_W  = ["crash","ban","hack","fraud","collapse","arrest","sell","dump","fear","crisis","decline","drop","fall","sanction","war","attack"]
BULL_W  = ["etf","adoption","approve","rally","surge","buy","bull","rise","record","halving","institutional","launch","fund","accumulate","breakout"]

# ═════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ═════════════════════════════════════════════════════════════════════════════
def pfmt(v, d=2):
    if v is None: return "—"
    try: return f"${v:,.{d}f}"
    except: return "—"

def pct_fmt(v):
    if v is None: return "—"
    try: return f"{'+'if v>=0 else ''}{v:.2f}%"
    except: return "—"

# ═════════════════════════════════════════════════════════════════════════════
#  EXCHANGES
# ═════════════════════════════════════════════════════════════════════════════
@st.cache_resource
def get_exchanges():
    return {
        "Binance":  ccxt.binance({"enableRateLimit": True}),
        "Kraken":   ccxt.kraken({"enableRateLimit": True}),
        "Coinbase": ccxt.coinbase({"enableRateLimit": True}),
        "Bybit":    ccxt.bybit({"enableRateLimit": True}),
    }

exchanges = get_exchanges()
BTC_SYM = {"Binance":"BTC/USDT","Kraken":"BTC/USD","Coinbase":"BTC/USD","Bybit":"BTC/USDT"}

def fetch_tickers():
    out = {}
    for name, ex in exchanges.items():
        try:
            t = ex.fetch_ticker(BTC_SYM[name])
            out[name] = {"price":t.get("last"), "bid":t.get("bid"), "ask":t.get("ask"),
                         "volume":t.get("quoteVolume") or t.get("baseVolume"),
                         "change":t.get("percentage"), "high":t.get("high"), "low":t.get("low")}
        except: out[name] = None
    return out

def aggregate_btc(tickers):
    prices  = [v["price"]  for v in tickers.values() if v and v.get("price")]
    highs   = [v["high"]   for v in tickers.values() if v and v.get("high")]
    lows    = [v["low"]    for v in tickers.values() if v and v.get("low")]
    changes = [v["change"] for v in tickers.values() if v and v.get("change") is not None]
    spread  = (max(prices)-min(prices))/min(prices)*100 if len(prices)>=2 else 0
    return {
        "price":  np.mean(prices)  if prices  else None,
        "high":   max(highs)       if highs   else None,
        "low":    min(lows)        if lows    else None,
        "change": np.mean(changes) if changes else None,
        "spread": spread,
        "prices": {k:v["price"] for k,v in tickers.items() if v and v.get("price")},
    }

def fetch_paxg_ticker():
    try:
        t = exchanges["Binance"].fetch_ticker("PAXG/USDT")
        return {"price":t.get("last"),"change":t.get("percentage"),
                "high":t.get("high"),"low":t.get("low")}
    except: return {"price":None,"change":None,"high":None,"low":None}

def fetch_ohlcv_btc(exname="Binance", tf="1h", limit=200):
    try:
        data = exchanges[exname].fetch_ohlcv(BTC_SYM[exname], tf, limit=limit)
        df   = pd.DataFrame(data, columns=["ts","open","high","low","close","volume"])
        df["ts"] = pd.to_datetime(df["ts"], unit="ms")
        return df.set_index("ts")
    except: return None

def fetch_ohlcv_paxg(tf="1h", limit=200):
    try:
        data = exchanges["Binance"].fetch_ohlcv("PAXG/USDT", tf, limit=limit)
        df   = pd.DataFrame(data, columns=["ts","open","high","low","close","volume"])
        df["ts"] = pd.to_datetime(df["ts"], unit="ms")
        return df.set_index("ts")
    except: return None

def fetch_orderbook(exname="Binance"):
    try: return exchanges[exname].fetch_order_book(BTC_SYM[exname], 20)
    except: return None

def fetch_fear_greed():
    try:
        d = requests.get("https://api.alternative.me/fng/?limit=1", timeout=5).json()["data"][0]
        return int(d["value"]), d["value_classification"]
    except: return None, None

def score_sent(text):
    if not text: return 0.0
    t = text.lower()
    if HAS_VADER: return vader.polarity_scores(t)["compound"]
    b = sum(1 for w in BULL_W if w in t)
    r = sum(1 for w in BEAR_W if w in t)
    tot = b+r; return (b-r)/tot if tot>0 else 0.0

def classify_rel(text):
    t = text.lower()
    return (sum(1 for w in BTC_KW if w in t),
            sum(1 for w in GOLD_KW if w in t),
            sum(1 for w in GEO_KW if w in t))

@st.cache_data(ttl=180)
def fetch_news():
    arts = []
    if not HAS_FEEDPARSER: return _mock_news()
    for src, url in NEWS_FEEDS:
        try:
            feed = feedparser.parse(url)
            for e in feed.entries[:8]:
                title   = e.get("title",""); summary = e.get("summary","")
                try:    pub = datetime(*e.published_parsed[:6])
                except: pub = datetime.utcnow()
                text = f"{title} {summary}"; sent = score_sent(text)
                br, gr, ger = classify_rel(text)
                if max(br,gr,ger)==0: continue
                arts.append({"source":src,"title":title[:115],"link":e.get("link",""),
                             "pub":pub,"sentiment":sent,"btc_rel":br,"gold_rel":gr,"geo_rel":ger})
        except: continue
    if not arts: return _mock_news()
    arts.sort(key=lambda x:x["pub"], reverse=True)
    return arts[:40]

def _mock_news():
    now = datetime.utcnow()
    return [
        {"source":"Reuters",      "title":"Fed holds rates; cautious stance signals no rush to cut",                 "pub":now-timedelta(minutes=8),  "sentiment":-0.18,"btc_rel":3,"gold_rel":3,"geo_rel":0,"link":""},
        {"source":"CoinDesk",     "title":"Bitcoin holds $65K as spot ETF inflows reach weekly record",               "pub":now-timedelta(minutes=22), "sentiment":0.62, "btc_rel":5,"gold_rel":0,"geo_rel":0,"link":""},
        {"source":"AP News",      "title":"Middle East ceasefire talks collapse, fighting intensifies in Gaza",       "pub":now-timedelta(minutes=38), "sentiment":-0.82,"btc_rel":0,"gold_rel":1,"geo_rel":5,"link":""},
        {"source":"MarketWatch",  "title":"Gold surges to 3-month high on safe-haven demand and geopolitical risk",  "pub":now-timedelta(minutes=51), "sentiment":0.45, "btc_rel":0,"gold_rel":5,"geo_rel":3,"link":""},
        {"source":"CoinTelegraph","title":"BlackRock BTC ETF accumulates record holdings — institutional wave",       "pub":now-timedelta(hours=1,minutes=5),"sentiment":0.81,"btc_rel":6,"gold_rel":0,"geo_rel":0,"link":""},
        {"source":"Reuters",      "title":"Treasury yields rise on strong jobs data; dollar strengthens",             "pub":now-timedelta(hours=1,minutes=24),"sentiment":-0.12,"btc_rel":2,"gold_rel":1,"geo_rel":0,"link":""},
        {"source":"AP News",      "title":"Houthi drone attack disrupts Red Sea shipping lane once more",             "pub":now-timedelta(hours=1,minutes=48),"sentiment":-0.75,"btc_rel":0,"gold_rel":1,"geo_rel":5,"link":""},
        {"source":"Reuters",      "title":"SEC signals wider crypto enforcement targeting DeFi platforms",            "pub":now-timedelta(hours=2,minutes=10),"sentiment":-0.58,"btc_rel":4,"gold_rel":0,"geo_rel":0,"link":""},
        {"source":"CoinDesk",     "title":"PAXG surges as gold-backed tokens see record demand amid volatility",      "pub":now-timedelta(hours=2,minutes=35),"sentiment":0.55,"btc_rel":1,"gold_rel":5,"geo_rel":2,"link":""},
        {"source":"Reuters",      "title":"Iran nuclear talks stall as US tensions escalate over sanctions",          "pub":now-timedelta(hours=3),   "sentiment":-0.71,"btc_rel":0,"gold_rel":2,"geo_rel":4,"link":""},
    ]

def news_score(articles):
    recent = [a for a in articles if (datetime.utcnow()-a["pub"]).total_seconds()<7200]
    btc_a  = [a for a in recent if a["btc_rel"]>0]
    geo_a  = [a for a in recent if a["geo_rel"]>2]
    scores, wts = [], []
    for a in btc_a:
        w = a["btc_rel"] * (1/max(1,(datetime.utcnow()-a["pub"]).total_seconds()/3600))
        scores.append(a["sentiment"]*w); wts.append(w)
    for a in geo_a:
        w = a["geo_rel"]*0.3; scores.append(a["sentiment"]*0.5*w); wts.append(w)
    if not wts: return 0.0
    return max(-100, min(100, sum(scores)/sum(wts)*100))

# ═════════════════════════════════════════════════════════════════════════════
#  INDICATORS
# ═════════════════════════════════════════════════════════════════════════════
def calc_rsi(s, p=14):
    d=s.diff(); g=d.clip(lower=0).rolling(p).mean(); l=-d.clip(upper=0).rolling(p).mean()
    return 100-(100/(1+g/(l+1e-10)))

def calc_macd(s, fast=12, slow=26, sig=9):
    m = s.ewm(span=fast).mean()-s.ewm(span=slow).mean()
    sg = m.ewm(span=sig).mean(); return m, sg, m-sg

def calc_bb(s, p=20, std=2):
    mid=s.rolling(p).mean(); sd=s.rolling(p).std()
    return mid+std*sd, mid, mid-std*sd

def calc_ema(s, p): return s.ewm(span=p).mean()

def detect_sfp(df, lookback=20):
    if df is None: return []
    sfps=[]; H,L,C=df["high"].values, df["low"].values, df["close"].values
    for i in range(lookback, len(df)):
        rh,rl = H[i-lookback:i].max(), L[i-lookback:i].min()
        if H[i]>rh and C[i]<rh: sfps.append({"ts":df.index[i],"type":"bearish","price":H[i]})
        elif L[i]<rl and C[i]>rl: sfps.append({"ts":df.index[i],"type":"bullish","price":L[i]})
    return sfps

def calc_key_levels(df):
    if df is None or len(df)<50: return [],[]
    h=df["high"].rolling(5,center=True).max(); l=df["low"].rolling(5,center=True).min()
    sh=df["high"][(df["high"]==h)&(df["high"]==df["high"].rolling(20,center=True).max())]
    sl=df["low"] [(df["low"] ==l)&(df["low"] ==df["low"] .rolling(20,center=True).min())]
    return sorted(sl.nsmallest(3).tolist()), sorted(sh.nlargest(3).tolist(), reverse=True)

def build_signals(df):
    sigs=[]
    if df is None or len(df)<50: return sigs
    c=df["close"]; rv=calc_rsi(c).iloc[-1]
    m,sg,h=calc_macd(c); mn,hn=m.iloc[-1],h.iloc[-1]
    e20=calc_ema(c,20).iloc[-1]; e50=calc_ema(c,50).iloc[-1]
    e200=calc_ema(c,200).iloc[-1] if len(df)>=200 else None
    bu,bm,bl=calc_bb(c); last=c.iloc[-1]
    va=df["volume"].rolling(20).mean().iloc[-1]; vn=df["volume"].iloc[-1]
    vr=vn/va if va>0 else 1
    sigs.append(("RSI",       f"{rv:.1f}",    "OVERBOUGHT" if rv>70 else "OVERSOLD" if rv<30 else "NEUTRAL",
                 "bear" if rv>70 else "bull" if rv<30 else "neu"))
    if mn>0 and hn>0: sigs.append(("MACD", f"{mn:.1f}", "BULLISH",   "bull"))
    elif mn<0 and hn<0: sigs.append(("MACD",f"{mn:.1f}", "BEARISH",   "bear"))
    else:               sigs.append(("MACD", f"{mn:.1f}", "CROSSING",  "neu"))
    if last>e20>e50:     sigs.append(("EMA 20/50", pfmt(e20,0), "BULL STACK","bull"))
    elif last<e20<e50:   sigs.append(("EMA 20/50", pfmt(e20,0), "BEAR STACK","bear"))
    else:                sigs.append(("EMA 20/50", pfmt(e20,0), "MIXED",     "neu"))
    if e200: sigs.append(("EMA 200", pfmt(e200,0), "ABOVE" if last>e200 else "BELOW",
                          "bull" if last>e200 else "bear"))
    if last>bu.iloc[-1]:  sigs.append(("BOLL BANDS", pfmt(bu.iloc[-1],0), "ABOVE UPPER","bear"))
    elif last<bl.iloc[-1]:sigs.append(("BOLL BANDS", pfmt(bl.iloc[-1],0), "BELOW LOWER","bull"))
    else:
        pb=(last-bl.iloc[-1])/(bu.iloc[-1]-bl.iloc[-1])*100
        sigs.append(("BOLL BANDS", f"{pb:.0f}%B", "MID RANGE","neu"))
    vb="bull" if df["close"].iloc[-1]>df["open"].iloc[-1] else "bear"
    if vr>1.5:   sigs.append(("VOLUME",f"{vr:.1f}x","HIGH VOL", vb))
    elif vr<0.6: sigs.append(("VOLUME",f"{vr:.1f}x","LOW VOL",  "neu"))
    else:        sigs.append(("VOLUME",f"{vr:.1f}x","NORMAL",   "neu"))
    return sigs

def tech_score(sigs):
    b=sum(1 for _,_,_,bias in sigs if bias=="bull")
    r=sum(1 for _,_,_,bias in sigs if bias=="bear")
    return (b-r)/len(sigs)*100 if sigs else 0

def unified(ts, ns, nw=0.35): return ts*(1-nw)+ns*nw

def build_setups(df, price):
    if df is None or len(df)<20 or not price: return None,None
    atr=(df["high"]-df["low"]).rolling(14).mean().iloc[-1]
    def mk(s):
        if s=="long": e=price-atr*.3; sl=price-atr*1.5; t1=price+atr; t2=price+atr*2.2; t3=price+atr*3.5
        else:         e=price+atr*.3; sl=price+atr*1.5; t1=price-atr; t2=price-atr*2.2; t3=price-atr*3.5
        rr=round(abs(t2-e)/abs(e-sl),1) if abs(e-sl)>0 else 0
        return {"entry":f"{pfmt(e-atr*.1,0)}–{pfmt(e+atr*.1,0)}", "sl":pfmt(sl,0),
                "tp1":pfmt(t1,0), "tp2":pfmt(t2,0), "tp3":pfmt(t3,0), "rr":f"1:{rr}"}
    return mk("long"), mk("short")

# ═════════════════════════════════════════════════════════════════════════════
#  CHARTS
# ═════════════════════════════════════════════════════════════════════════════
BASE=dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#07070c",
          font=dict(family="Share Tech Mono", color="#484868", size=9),
          margin=dict(l=4,r=4,t=20,b=4))
GRID=dict(gridcolor="#101020", showgrid=True, zeroline=False)

def chart_ohlcv(df, sfps, title, accent="#ffb340", height=305):
    fig=make_subplots(rows=3,cols=1,row_heights=[0.62,0.19,0.19],
                      shared_xaxes=True,vertical_spacing=0.01)
    # Candles
    fig.add_trace(go.Candlestick(
        x=df.index, open=df["open"], high=df["high"], low=df["low"], close=df["close"],
        increasing=dict(fillcolor="#1de9d8", line=dict(color="#1de9d8",width=1)),
        decreasing=dict(fillcolor="#ff4466", line=dict(color="#ff4466",width=1)),
        showlegend=False), row=1,col=1)
    # EMAs
    fig.add_trace(go.Scatter(x=df.index,y=calc_ema(df["close"],20),
        line=dict(color=accent,width=1.3),name="EMA20",showlegend=True), row=1,col=1)
    fig.add_trace(go.Scatter(x=df.index,y=calc_ema(df["close"],50),
        line=dict(color="#2e2e46",width=1,dash="dot"),name="EMA50",showlegend=True), row=1,col=1)
    # Bollinger
    bu,bm,bl=calc_bb(df["close"])
    fig.add_trace(go.Scatter(x=df.index,y=bu,line=dict(color="#1c1c30",width=1),showlegend=False),row=1,col=1)
    fig.add_trace(go.Scatter(x=df.index,y=bl,line=dict(color="#1c1c30",width=1),
        fill="tonexty",fillcolor="rgba(28,28,48,0.07)",showlegend=False),row=1,col=1)
    # SFP markers
    for s in [x for x in sfps if x["type"]=="bullish"]:
        fig.add_trace(go.Scatter(x=[s["ts"]],y=[s["price"]],mode="markers",
            marker=dict(symbol="triangle-up",color="#1de9d8",size=7),showlegend=False),row=1,col=1)
    for s in [x for x in sfps if x["type"]=="bearish"]:
        fig.add_trace(go.Scatter(x=[s["ts"]],y=[s["price"]],mode="markers",
            marker=dict(symbol="triangle-down",color="#ff4466",size=7),showlegend=False),row=1,col=1)
    # Volume
    vc=["#1de9d8" if c>=o else "#ff4466" for c,o in zip(df["close"],df["open"])]
    fig.add_trace(go.Bar(x=df.index,y=df["volume"],marker_color=vc,opacity=0.45,showlegend=False),row=2,col=1)
    # RSI
    rsi=calc_rsi(df["close"])
    fig.add_trace(go.Scatter(x=df.index,y=rsi,line=dict(color=accent,width=1.4),showlegend=False),row=3,col=1)
    fig.add_hline(y=70,line=dict(color="#ff4466",width=0.6,dash="dot"),row=3,col=1)
    fig.add_hline(y=30,line=dict(color="#1de9d8",width=0.6,dash="dot"),row=3,col=1)
    fig.update_layout(**BASE,
        title=dict(text=title,font=dict(color=accent,size=9),x=0.01),
        height=height, xaxis_rangeslider_visible=False,
        xaxis=GRID, xaxis2=GRID, xaxis3=GRID,
        yaxis=dict(**GRID,side="right"),
        yaxis2=dict(**GRID,side="right"),
        yaxis3=dict(**GRID,side="right",range=[0,100]),
        legend=dict(orientation="h",x=0,y=1.07,font=dict(size=8,color="#484868"),bgcolor="rgba(0,0,0,0)"))
    return fig

def build_geo_map():
    m=folium.Map(location=[32.0,38.0],zoom_start=4,tiles=None,prefer_canvas=True)
    folium.TileLayer(tiles="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png",
        attr="CartoDB",max_zoom=19).add_to(m)
    for ev in GEO_EVENTS:
        col=INTENSITY_COL.get(ev["intensity"],"#ffb340")
        r=12 if ev["intensity"]=="high" else 8 if ev["intensity"]=="medium" else 5
        folium.CircleMarker([ev["lat"],ev["lon"]],radius=r,color=col,
            fill=True,fill_color=col,fill_opacity=0.22,weight=2,
            tooltip=f"<b style='color:{col};font-family:monospace;'>{ev['label']}</b><br><span style='font-size:10px;'>{ev['desc']}</span>").add_to(m)
        folium.CircleMarker([ev["lat"],ev["lon"]],radius=r+7,color=col,
            fill=False,weight=1,opacity=0.16).add_to(m)
        folium.Marker([ev["lat"],ev["lon"]],icon=folium.DivIcon(
            html=f'<div style="font-family:Share Tech Mono,monospace;font-size:7px;color:{col};white-space:nowrap;margin-left:14px;margin-top:-4px;">{ev["label"]}</div>',
            icon_size=(180,14),icon_anchor=(0,7))).add_to(m)
    m.get_root().html.add_child(folium.Element("""<style>
    .leaflet-container{background:#07070c!important;}
    .leaflet-tooltip{background:#0c0c14;border:1px solid #222234;color:#f0f0ff;font-family:Share Tech Mono,monospace;font-size:10px;border-radius:2px;}
    .leaflet-popup-content-wrapper{background:#0c0c14;border:1px solid #222234;color:#f0f0ff;border-radius:2px;}
    .leaflet-popup-tip{background:#0c0c14;}
    </style>"""))
    return m

def build_geo_plotly():
    fig=go.Figure(go.Scattergeo(
        lat=[e["lat"] for e in GEO_EVENTS],lon=[e["lon"] for e in GEO_EVENTS],
        mode="markers+text",
        marker=dict(size=[14 if e["intensity"]=="high" else 9 if e["intensity"]=="medium" else 6 for e in GEO_EVENTS],
                    color=[INTENSITY_COL.get(e["intensity"],"#ffb340") for e in GEO_EVENTS],
                    opacity=0.85,line=dict(width=1,color=[INTENSITY_COL.get(e["intensity"],"#ffb340") for e in GEO_EVENTS])),
        text=[e["label"] for e in GEO_EVENTS],textposition="top right",
        textfont=dict(family="Share Tech Mono",size=8,color="#9090b8")))
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
        geo=dict(bgcolor="#07070c",landcolor="#0d0d18",oceancolor="#060610",
                 showocean=True,showland=True,showcoastlines=True,coastlinecolor="#181826",
                 showframe=False,showcountries=True,countrycolor="#121224",
                 projection_type="natural earth",center=dict(lat=32,lon=38),
                 lonaxis_range=[10,80],lataxis_range=[5,65]),
        margin=dict(l=0,r=0,t=0,b=0),height=350,
        font=dict(family="Share Tech Mono",color="#484868"))
    return fig

# ═════════════════════════════════════════════════════════════════════════════
#  REUSABLE RENDERERS
# ═════════════════════════════════════════════════════════════════════════════
def render_signals(sigs, gold=False):
    for name,val,label,bias in sigs:
        if gold:
            rc = "sg" if bias != "bear" else "sr"
            vc = "vg" if bias == "bull" else "vr" if bias == "bear" else "vg"
        else:
            rc = "sb" if bias=="bull" else "sr" if bias=="bear" else "sn"
            vc = "vb" if bias=="bull" else "vr" if bias=="bear" else "vn"
        st.markdown(
            f'<div class="sig-row {rc}"><span class="sig-nm">{name}'
            f'<span class="sig-val">{val}</span></span>'
            f'<span class="{vc}">{label}</span></div>',
            unsafe_allow_html=True)

def render_levels(sup, res):
    lv1,lv2 = st.columns(2)
    with lv1:
        st.markdown('<div class="sec">Support</div>', unsafe_allow_html=True)
        for i,lvl in enumerate(sup):
            lbl=["Major","Strong","Critical"][i] if i<3 else f"S{i+1}"
            st.markdown(f'<div class="lrow ls"><span class="ln">{lbl}</span><span class="lps">{pfmt(lvl,0)}</span></div>',unsafe_allow_html=True)
        if not sup: st.markdown('<div style="font-family:Share Tech Mono;font-size:0.56rem;color:#252540;">—</div>',unsafe_allow_html=True)
    with lv2:
        st.markdown('<div class="sec sc">Resistance</div>', unsafe_allow_html=True)
        for i,lvl in enumerate(res):
            lbl=["Immed","Major","Strong"][i] if i<3 else f"R{i+1}"
            st.markdown(f'<div class="lrow lr"><span class="ln">{lbl}</span><span class="lpr">{pfmt(lvl,0)}</span></div>',unsafe_allow_html=True)
        if not res: st.markdown('<div style="font-family:Share Tech Mono;font-size:0.56rem;color:#252540;">—</div>',unsafe_allow_html=True)

def render_setups(long_s, short_s):
    sc1,sc2 = st.columns(2)
    with sc1:
        if long_s:
            st.markdown(f"""<div class="setup setup-l">
  <div class="setup-hdr"><span class="stag-l">&#9650; LONG</span><span class="snote">ATR-derived</span></div>
  <div class="sgrid">
    <span class="sgl">Entry</span><span class="sgv">{long_s['entry']}</span>
    <span class="sgl">SL</span><span class="sgv" style="color:#ff4466;">{long_s['sl']}</span>
    <span class="sgl">TP1</span><span class="sgv sgtp">{long_s['tp1']}</span>
    <span class="sgl">TP2</span><span class="sgv sgtp">{long_s['tp2']}</span>
    <span class="sgl">TP3</span><span class="sgv sgtp">{long_s['tp3']}</span>
    <span class="sgl">R/R</span><span class="sgv sgrr">{long_s['rr']}</span>
  </div></div>""", unsafe_allow_html=True)
    with sc2:
        if short_s:
            st.markdown(f"""<div class="setup setup-s">
  <div class="setup-hdr"><span class="stag-s">&#9660; SHORT</span><span class="snote">ATR-derived</span></div>
  <div class="sgrid">
    <span class="sgl">Entry</span><span class="sgv">{short_s['entry']}</span>
    <span class="sgl">SL</span><span class="sgv" style="color:#ff4466;">{short_s['sl']}</span>
    <span class="sgl">TP1</span><span class="sgv sgtp">{short_s['tp1']}</span>
    <span class="sgl">TP2</span><span class="sgv sgtp">{short_s['tp2']}</span>
    <span class="sgl">TP3</span><span class="sgv sgtp">{short_s['tp3']}</span>
    <span class="sgl">R/R</span><span class="sgv sgrr">{short_s['rr']}</span>
  </div></div>""", unsafe_allow_html=True)

def render_sfps(sfps):
    if sfps:
        s1,s2 = st.columns(2)
        for i,s in enumerate(reversed(sfps[-4:])):
            c = s1 if i%2==0 else s2
            sc = "sfb" if s["type"]=="bullish" else "sfr"
            arr = "&#9650;" if s["type"]=="bullish" else "&#9660;"
            with c:
                st.markdown(f'<div class="sfp-row"><span class="{sc}">{arr} {s["type"][:4].upper()}</span><span class="sfp">{pfmt(s["price"],0)}</span></div>',unsafe_allow_html=True)
    else:
        st.markdown('<div style="font-family:Share Tech Mono;font-size:0.56rem;color:#252540;">No SFPs detected</div>',unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
#  TOP CONTROLS
# ═════════════════════════════════════════════════════════════════════════════
ct1,ct2,ct3,ct4 = st.columns([0.75,0.75,0.55,5])
with ct1: timeframe = st.selectbox("tf",["1m","5m","15m","1h","4h","1d"],index=3,label_visibility="collapsed")
with ct2: chart_ex  = st.selectbox("ex",list(exchanges.keys()),label_visibility="collapsed")
with ct3: st.button("⟳ Refresh")
with ct4:
    st.markdown(f"<div style='font-family:Share Tech Mono;font-size:0.45rem;color:#252540;padding-top:0.6rem;'>"
                f"{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC &nbsp;·&nbsp; NEWS 3MIN</div>",
                unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
#  ANIMATED CYBER-EYE HEADER
#  Uses components.html() so the SVG renders properly (markdown strips SVG)
# ═════════════════════════════════════════════════════════════════════════════
_EYE_COMPONENT = """
<!DOCTYPE html>
<html>
<head>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Exo+2:wght@900&family=Share+Tech+Mono&display=swap');
  * { margin:0; padding:0; box-sizing:border-box; }
  body { background:transparent; display:flex; flex-direction:column; align-items:center; padding:6px 0 4px; }

  .r-outer { animation: rOut 16s linear infinite; transform-origin: 56px 56px; }
  .r-mid   { animation: rMid  9s linear infinite; transform-origin: 56px 56px; }
  .r-inner { animation: rIn  13s linear infinite; transform-origin: 56px 56px; }
  @keyframes rOut { to { transform: rotate(360deg);  } }
  @keyframes rMid { to { transform: rotate(-360deg); } }
  @keyframes rIn  { to { transform: rotate(-360deg); } }

  .e-iris  { animation: iBreath 3.8s ease-in-out infinite; transform-origin: 56px 56px; }
  @keyframes iBreath { 0%,100%{transform:scale(1);opacity:1;} 50%{transform:scale(0.86);opacity:0.78;} }

  .e-pupil { animation: pBlink 5s ease-in-out infinite; transform-origin: 56px 56px; }
  @keyframes pBlink {
    0%,38%,52%,100% { transform: scaleY(1); }
    44%,46%          { transform: scaleY(0.06); }
  }

  .e-scan  { animation: scanY 2.8s ease-in-out infinite; }
  @keyframes scanY {
    0%   { transform: translateY(-20px); opacity: 0;   }
    12%  {                               opacity: 0.8; }
    88%  {                               opacity: 0.8; }
    100% { transform: translateY(20px);  opacity: 0;   }
  }

  .eye-svg { animation: eGlow 3.8s ease-in-out infinite; display:block; }
  @keyframes eGlow {
    0%,100% { filter: drop-shadow(0 0 5px rgba(29,233,216,0.55)); }
    50%      { filter: drop-shadow(0 0 20px rgba(29,233,216,0.9)) drop-shadow(0 0 45px rgba(29,233,216,0.3)); }
  }

  .eye-title {
    font-family: 'Exo 2', sans-serif; font-size: 15px; font-weight: 900;
    letter-spacing: 0.32em; text-transform: uppercase; color: #e8eeff;
    margin-top: 7px; text-shadow: 0 0 28px rgba(29,233,216,0.25);
  }
  .eye-sub {
    font-family: 'Share Tech Mono', monospace; font-size: 7.5px;
    letter-spacing: 0.18em; color: #3a4868; margin-top: 4px;
    display: flex; align-items: center; gap: 10px;
  }
  .eye-sub::before, .eye-sub::after {
    content: ''; flex: 1; width: 80px; height: 1px;
    background: linear-gradient(90deg, transparent, #2a3050);
  }
  .eye-sub::after { background: linear-gradient(270deg, transparent, #2a3050); }
  .livepill {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 2px 6px; border-radius: 2px;
    border: 1px solid rgba(29,233,216,0.3); background: rgba(29,233,216,0.07);
    font-size: 7px; color: #1de9d8; letter-spacing: 0.1em;
  }
  .ldot {
    width: 5px; height: 5px; border-radius: 50%;
    background: #1de9d8; box-shadow: 0 0 5px rgba(29,233,216,0.5);
    animation: ldBlink 1.4s ease-in-out infinite;
  }
  @keyframes ldBlink { 0%,100%{opacity:1;} 50%{opacity:0.08;} }
</style>
</head>
<body>
<svg class="eye-svg" width="112" height="112" viewBox="0 0 112 112" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <radialGradient id="irisG" cx="50%" cy="50%" r="50%">
      <stop offset="0%"   stop-color="#1de9d8" stop-opacity="0.9"/>
      <stop offset="55%"  stop-color="#007070" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#001818" stop-opacity="0.05"/>
    </radialGradient>
    <radialGradient id="pupilG" cx="40%" cy="38%" r="55%">
      <stop offset="0%"   stop-color="#001c1c"/>
      <stop offset="100%" stop-color="#1de9d8" stop-opacity="0.2"/>
    </radialGradient>
    <clipPath id="eyeClip">
      <ellipse cx="56" cy="56" rx="30" ry="19"/>
    </clipPath>
    <linearGradient id="scanG" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%"   stop-color="#1de9d8" stop-opacity="0"/>
      <stop offset="50%"  stop-color="#1de9d8" stop-opacity="0.6"/>
      <stop offset="100%" stop-color="#1de9d8" stop-opacity="0"/>
    </linearGradient>
  </defs>

  <!-- Outer ring: slow clockwise with tick marks -->
  <g class="r-outer">
    <circle cx="56" cy="56" r="52" fill="none" stroke="#1de9d8" stroke-width="0.5" stroke-opacity="0.18"/>
    <circle cx="56" cy="56" r="52" fill="none" stroke="#1de9d8" stroke-width="0.5" stroke-dasharray="1.5 7.2" stroke-opacity="0.35"/>
    <line x1="56" y1="4"  x2="56" y2="12" stroke="#1de9d8" stroke-width="1.4" stroke-opacity="0.7" transform="rotate(0 56 56)"/>
    <line x1="56" y1="4"  x2="56" y2="12" stroke="#1de9d8" stroke-width="1.4" stroke-opacity="0.7" transform="rotate(90 56 56)"/>
    <line x1="56" y1="4"  x2="56" y2="12" stroke="#1de9d8" stroke-width="1.4" stroke-opacity="0.7" transform="rotate(180 56 56)"/>
    <line x1="56" y1="4"  x2="56" y2="12" stroke="#1de9d8" stroke-width="1.4" stroke-opacity="0.7" transform="rotate(270 56 56)"/>
    <line x1="56" y1="4"  x2="56" y2="9"  stroke="#1de9d8" stroke-width="0.8" stroke-opacity="0.38" transform="rotate(30 56 56)"/>
    <line x1="56" y1="4"  x2="56" y2="9"  stroke="#1de9d8" stroke-width="0.8" stroke-opacity="0.38" transform="rotate(60 56 56)"/>
    <line x1="56" y1="4"  x2="56" y2="9"  stroke="#1de9d8" stroke-width="0.8" stroke-opacity="0.38" transform="rotate(120 56 56)"/>
    <line x1="56" y1="4"  x2="56" y2="9"  stroke="#1de9d8" stroke-width="0.8" stroke-opacity="0.38" transform="rotate(150 56 56)"/>
    <line x1="56" y1="4"  x2="56" y2="9"  stroke="#1de9d8" stroke-width="0.8" stroke-opacity="0.38" transform="rotate(210 56 56)"/>
    <line x1="56" y1="4"  x2="56" y2="9"  stroke="#1de9d8" stroke-width="0.8" stroke-opacity="0.38" transform="rotate(240 56 56)"/>
    <line x1="56" y1="4"  x2="56" y2="9"  stroke="#1de9d8" stroke-width="0.8" stroke-opacity="0.38" transform="rotate(300 56 56)"/>
    <line x1="56" y1="4"  x2="56" y2="9"  stroke="#1de9d8" stroke-width="0.8" stroke-opacity="0.38" transform="rotate(330 56 56)"/>
    <path d="M56,5 A51,51 0 0,1 95,21" fill="none" stroke="#1de9d8" stroke-width="1.2" stroke-opacity="0.5"/>
    <path d="M56,5 A51,51 0 0,0 17,21" fill="none" stroke="#1de9d8" stroke-width="1.2" stroke-opacity="0.5"/>
  </g>

  <!-- Mid ring: counter-clockwise dashed with 45deg accents -->
  <g class="r-mid">
    <circle cx="56" cy="56" r="42" fill="none" stroke="#1de9d8" stroke-width="0.5" stroke-dasharray="4 8" stroke-opacity="0.22"/>
    <line x1="56" y1="14" x2="56" y2="20" stroke="#1de9d8" stroke-width="1.2" stroke-opacity="0.55" transform="rotate(45 56 56)"/>
    <line x1="56" y1="14" x2="56" y2="20" stroke="#1de9d8" stroke-width="1.2" stroke-opacity="0.55" transform="rotate(135 56 56)"/>
    <line x1="56" y1="14" x2="56" y2="20" stroke="#1de9d8" stroke-width="1.2" stroke-opacity="0.55" transform="rotate(225 56 56)"/>
    <line x1="56" y1="14" x2="56" y2="20" stroke="#1de9d8" stroke-width="1.2" stroke-opacity="0.55" transform="rotate(315 56 56)"/>
  </g>

  <!-- Inner targeting ring: slow reverse -->
  <g class="r-inner">
    <circle cx="56" cy="56" r="32" fill="none" stroke="#1de9d8" stroke-width="0.4" stroke-dasharray="2 10" stroke-opacity="0.18"/>
  </g>

  <!-- Sclera -->
  <ellipse cx="56" cy="56" rx="30" ry="19" fill="#040408" stroke="#1de9d8" stroke-width="0.8" stroke-opacity="0.5"/>

  <!-- Eyelid contours -->
  <path d="M26,56 Q41,39 56,39 Q71,39 86,56" fill="none" stroke="#1de9d8" stroke-width="0.5" stroke-opacity="0.22"/>
  <path d="M26,56 Q41,73 56,73 Q71,73 86,56" fill="none" stroke="#1de9d8" stroke-width="0.5" stroke-opacity="0.22"/>

  <!-- Iris: breathes in/out -->
  <g class="e-iris">
    <circle cx="56" cy="56" r="14" fill="url(#irisG)"/>
    <circle cx="56" cy="56" r="11" fill="none" stroke="#1de9d8" stroke-width="0.6" stroke-opacity="0.4"/>
    <circle cx="56" cy="56" r="7.5" fill="none" stroke="#1de9d8" stroke-width="0.4" stroke-opacity="0.28"/>
    <line x1="56" y1="42" x2="56" y2="45" stroke="#1de9d8" stroke-width="0.5" stroke-opacity="0.4" transform="rotate(0 56 56)"/>
    <line x1="56" y1="42" x2="56" y2="45" stroke="#1de9d8" stroke-width="0.5" stroke-opacity="0.4" transform="rotate(60 56 56)"/>
    <line x1="56" y1="42" x2="56" y2="45" stroke="#1de9d8" stroke-width="0.5" stroke-opacity="0.4" transform="rotate(120 56 56)"/>
    <line x1="56" y1="42" x2="56" y2="45" stroke="#1de9d8" stroke-width="0.5" stroke-opacity="0.4" transform="rotate(180 56 56)"/>
    <line x1="56" y1="42" x2="56" y2="45" stroke="#1de9d8" stroke-width="0.5" stroke-opacity="0.4" transform="rotate(240 56 56)"/>
    <line x1="56" y1="42" x2="56" y2="45" stroke="#1de9d8" stroke-width="0.5" stroke-opacity="0.4" transform="rotate(300 56 56)"/>
  </g>

  <!-- Pupil: blinks vertically -->
  <g class="e-pupil">
    <circle cx="56" cy="56" r="6" fill="url(#pupilG)"/>
    <ellipse cx="58.5" cy="53.5" rx="1.8" ry="1.4" fill="#1de9d8" opacity="0.55"/>
  </g>

  <!-- Scan line sweeping through eye -->
  <g class="e-scan" clip-path="url(#eyeClip)">
    <line x1="26" y1="56" x2="86" y2="56" stroke="#1de9d8" stroke-width="0.9" stroke-opacity="0.7"/>
    <rect x="26" y="54" width="60" height="4" fill="url(#scanG)" opacity="0.38"/>
  </g>

  <!-- Corner crosshairs -->
  <line x1="26" y1="50" x2="26" y2="56" stroke="#1de9d8" stroke-width="0.9" stroke-opacity="0.55"/>
  <line x1="18" y1="56" x2="26" y2="56" stroke="#1de9d8" stroke-width="0.9" stroke-opacity="0.55"/>
  <line x1="86" y1="50" x2="86" y2="56" stroke="#1de9d8" stroke-width="0.9" stroke-opacity="0.55"/>
  <line x1="86" y1="56" x2="94" y2="56" stroke="#1de9d8" stroke-width="0.9" stroke-opacity="0.55"/>
  <line x1="26" y1="56" x2="26" y2="62" stroke="#1de9d8" stroke-width="0.9" stroke-opacity="0.55"/>
  <line x1="86" y1="56" x2="86" y2="62" stroke="#1de9d8" stroke-width="0.9" stroke-opacity="0.55"/>
</svg>

<div class="eye-title">SITUATION&nbsp;MONITOR</div>
<div class="eye-sub">
  BTC &nbsp;&middot;&nbsp; PAXG/GOLD &nbsp;&middot;&nbsp; GEO&#8209;INTEL &nbsp;&middot;&nbsp; LIVE NEWS
  &nbsp;&nbsp;
  <span class="livepill"><span class="ldot"></span>LIVE</span>
</div>
</body>
</html>
"""
components.html(_EYE_COMPONENT, height=185, scrolling=False)

# ═════════════════════════════════════════════════════════════════════════════
#  FETCH DATA
# ═════════════════════════════════════════════════════════════════════════════
with st.spinner(""):
    tickers       = fetch_tickers()
    paxg_tick     = fetch_paxg_ticker()
    df_btc        = fetch_ohlcv_btc(chart_ex, timeframe, limit=200)
    df_paxg       = fetch_ohlcv_paxg(timeframe, limit=200)
    ob            = fetch_orderbook(chart_ex)
    fg_val,fg_lbl = fetch_fear_greed()
    articles      = fetch_news()

btc_agg = aggregate_btc(tickers)
avg_p   = btc_agg.get("price")
paxg_p  = paxg_tick.get("price")

btc_sfps              = detect_sfp(df_btc)
btc_signals           = build_signals(df_btc)
btc_sup,  btc_res     = calc_key_levels(df_btc)
btc_long, btc_short   = build_setups(df_btc, avg_p)

paxg_sfps             = detect_sfp(df_paxg)
paxg_signals          = build_signals(df_paxg)
paxg_sup,  paxg_res   = calc_key_levels(df_paxg)
paxg_long, paxg_short = build_setups(df_paxg, paxg_p)

ts  = tech_score(btc_signals)
ns  = news_score(articles)
uni = unified(ts, ns)

# ── Ticker strip ──────────────────────────────────────────────────────────────
items=[]
for n,t in tickers.items():
    if t and t.get("price"):
        chg=t["change"] or 0; cc="#1de9d8" if chg>=0 else "#ff4466"
        ec=EX_COLORS.get(n,"#ffb340")
        items.append(f'<span style="color:{ec};">{n}</span> <span style="color:#f0f0ff;">{pfmt(t["price"])}</span> <span style="color:{cc};">{pct_fmt(chg)}</span><span class="tsep"> &nbsp;·&nbsp; </span>')
if paxg_p:
    pchg=paxg_tick.get("change") or 0; pc="#1de9d8" if pchg>=0 else "#ff4466"
    items.append(f'<span style="color:#f0d060;">PAXG</span> <span style="color:#f0f0ff;">{pfmt(paxg_p)}</span> <span style="color:{pc};">{pct_fmt(pchg)}</span><span class="tsep"> &nbsp;·&nbsp; </span>')
items.append(f'<span style="color:#484868;">SIGNAL</span> <span style="color:{"#1de9d8" if uni>=0 else "#ff4466"};">{uni:+.1f}</span><span class="tsep"> &nbsp;·&nbsp; </span>')
items.append(f'<span style="color:#484868;">NEWS</span> <span style="color:#ffb340;">{len(articles)}</span><span class="tsep"> &nbsp;·&nbsp; </span>')
st.markdown(f'<div class="ticker-wrap"><div class="ticker-inner">{"".join(items*4)}</div></div>',unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
#  ROW 1 — BTC Chart  |  PAXG Chart   (side-by-side)
# ═════════════════════════════════════════════════════════════════════════════
ch_l, ch_r = st.columns(2)

with ch_l:
    chg = btc_agg.get("change",0) or 0
    cc  = "#1de9d8" if chg>=0 else "#ff4466"
    st.markdown(f"""
<div class="price-hero">
  <div class="ph-label">Bitcoin — Avg 4 Exchanges</div>
  <div class="ph-price" style="color:#ffb340;">{pfmt(avg_p)}</div>
  <div class="ph-meta"><span style="color:{cc};">{pct_fmt(chg)}</span>&nbsp;·&nbsp;H:{pfmt(btc_agg.get('high'),0)}&nbsp;L:{pfmt(btc_agg.get('low'),0)}</div>
  <div class="ph-ex">{" &nbsp;·&nbsp; ".join([f'<span style="color:{EX_COLORS.get(n,"#888")};">{n}: {pfmt(p,0)}</span>' for n,p in btc_agg.get("prices",{}).items()])}</div>
</div>""", unsafe_allow_html=True)
    st.markdown('<div class="sec sa">BTC/USD — EMA · BB · Volume · RSI</div>', unsafe_allow_html=True)
    if df_btc is not None:
        st.plotly_chart(chart_ohlcv(df_btc, btc_sfps, f"BTC — {chart_ex} — {timeframe}", "#ffb340", 305),
                        use_container_width=True, config={"displayModeBar":False})

with ch_r:
    pchg = paxg_tick.get("change",0) or 0
    pc   = "#1de9d8" if pchg>=0 else "#ff4466"
    st.markdown(f"""
<div class="price-hero gh">
  <div class="ph-label">PAX Gold — PAXG/USDT — Binance</div>
  <div class="ph-price" style="color:#f0d060;">{pfmt(paxg_p) if paxg_p else "—"}</div>
  <div class="ph-meta"><span style="color:{pc};">{pct_fmt(pchg)}</span>&nbsp;·&nbsp;H:{pfmt(paxg_tick.get('high'),0)}&nbsp;L:{pfmt(paxg_tick.get('low'),0)}</div>
  <div class="ph-ex" style="color:#484868;">Tokenised gold · 1 PAXG ≈ 1 troy oz</div>
</div>""", unsafe_allow_html=True)
    st.markdown('<div class="sec sg">PAXG/USDT — EMA · BB · Volume · RSI</div>', unsafe_allow_html=True)
    if df_paxg is not None:
        st.plotly_chart(chart_ohlcv(df_paxg, paxg_sfps, f"PAXG/USDT — Binance — {timeframe}", "#f0d060", 305),
                        use_container_width=True, config={"displayModeBar":False})
    else:
        st.markdown('<div style="font-family:Share Tech Mono;font-size:0.6rem;color:#252540;padding:1rem;">PAXG data unavailable</div>',unsafe_allow_html=True)

st.markdown('<div class="gl"></div>', unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
#  ROW 2 — BTC indicators  |  PAXG indicators   (side-by-side)
# ═════════════════════════════════════════════════════════════════════════════
ind_l, ind_r = st.columns(2)

with ind_l:
    st.markdown('<div class="sec sa">BTC Signals</div>', unsafe_allow_html=True)
    render_signals(btc_signals)
    st.markdown('<div class="gl"></div>', unsafe_allow_html=True)
    st.markdown('<div class="sec sa">Key Levels — BTC</div>', unsafe_allow_html=True)
    render_levels(btc_sup, btc_res)
    st.markdown('<div class="gl"></div>', unsafe_allow_html=True)
    st.markdown('<div class="sec sa">Trade Setups — BTC</div>', unsafe_allow_html=True)
    render_setups(btc_long, btc_short)
    st.markdown('<div class="gl"></div>', unsafe_allow_html=True)
    st.markdown('<div class="sec sa">SFPs — BTC</div>', unsafe_allow_html=True)
    render_sfps(btc_sfps)

with ind_r:
    st.markdown('<div class="sec sg">PAXG Signals</div>', unsafe_allow_html=True)
    render_signals(paxg_signals, gold=True)
    st.markdown('<div class="gl"></div>', unsafe_allow_html=True)
    st.markdown('<div class="sec sg">Key Levels — PAXG</div>', unsafe_allow_html=True)
    render_levels(paxg_sup, paxg_res)
    st.markdown('<div class="gl"></div>', unsafe_allow_html=True)
    st.markdown('<div class="sec sg">Trade Setups — PAXG</div>', unsafe_allow_html=True)
    render_setups(paxg_long, paxg_short)
    st.markdown('<div class="gl"></div>', unsafe_allow_html=True)
    st.markdown('<div class="sec sg">SFPs — PAXG</div>', unsafe_allow_html=True)
    render_sfps(paxg_sfps)

st.markdown('<div class="gl"></div>', unsafe_allow_html=True)

# ═════════════════════════════════════════════════════════════════════════════
#  ROW 3 — Geo map + Score  |  News + Outlook + F&G + OB
# ═════════════════════════════════════════════════════════════════════════════
geo_col, news_col = st.columns([1.08, 1])

with geo_col:

    # ── Unified score ─────────────────────────────────────────────────────────
    if uni>=30:    sc,stag,sbg="#1de9d8","STRONG BUY","rgba(29,233,216,0.08)"
    elif uni>=10:  sc,stag,sbg="#1de9d8","BUY","rgba(29,233,216,0.05)"
    elif uni>=-10: sc,stag,sbg="#ffb340","NEUTRAL","rgba(255,179,64,0.06)"
    elif uni>=-30: sc,stag,sbg="#ff4466","SELL","rgba(255,68,102,0.06)"
    else:          sc,stag,sbg="#ff4466","STRONG SELL","rgba(255,68,102,0.09)"
    bull_n=sum(1 for _,_,_,b in btc_signals if b=="bull")
    bear_n=sum(1 for _,_,_,b in btc_signals if b=="bear")
    nb=len([a for a in articles[:15] if a["sentiment"]>0.1 and a["btc_rel"]>0])
    nr=len([a for a in articles[:15] if a["sentiment"]<-0.1 and a["btc_rel"]>0])

    st.markdown(f"""
<div class="uscore">
  <div style="position:relative;width:84px;height:84px;flex-shrink:0;">
    <svg width="84" height="84" viewBox="0 0 84 84">
      <circle cx="42" cy="42" r="36" fill="none" stroke="#181826" stroke-width="4"/>
      <circle cx="42" cy="42" r="36" fill="none" stroke="{sc}" stroke-width="4"
        stroke-dasharray="{(uni+100)/200*226:.1f} 226" stroke-dashoffset="56.5"
        style="filter:drop-shadow(0 0 5px {sc});"/>
    </svg>
    <div style="position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);text-align:center;">
      <div style="font-family:Exo 2,sans-serif;font-size:1.2rem;font-weight:900;color:{sc};line-height:1;">{uni:+.0f}</div>
      <div style="font-family:Share Tech Mono,monospace;font-size:0.38rem;color:{sc};letter-spacing:0.12em;">SCORE</div>
    </div>
  </div>
  <div>
    <div class="uscore-label">Unified Intelligence Score</div>
    <div style="margin:0.14rem 0;"><span class="uscore-tag" style="background:{sbg};color:{sc};border:1px solid {sc}40;">{stag}</span></div>
    <div style="font-family:Share Tech Mono;font-size:0.44rem;color:#484868;">TECH {ts:+.0f} &nbsp;·&nbsp; NEWS {ns:+.0f}</div>
  </div>
  <div class="ugrid">
    <div class="uc">BULL<span style="color:#1de9d8;">{bull_n}</span></div>
    <div class="uc">BEAR<span style="color:#ff4466;">{bear_n}</span></div>
    <div class="uc">F&G<span style="color:{"#ff4466" if (fg_val or 50)>=75 else "#ffb340" if (fg_val or 50)>=45 else "#1de9d8"};">{fg_val or "—"}</span></div>
    <div class="uc">NEWS+<span style="color:#1de9d8;">{nb}</span></div>
    <div class="uc">NEWS-<span style="color:#ff4466;">{nr}</span></div>
    <div class="uc">SPREAD<span style="color:{"#ff4466" if btc_agg.get("spread",0)>0.3 else "#ffb340"};">{btc_agg.get("spread",0):.3f}%</span></div>
  </div>
</div>""", unsafe_allow_html=True)

    # ── Geo map ───────────────────────────────────────────────────────────────
    st.markdown('<div class="sec sc">&#9632; Geo-Intel — Conflict &amp; Risk Zones</div>', unsafe_allow_html=True)
    st.markdown('<div class="geo-wrap">', unsafe_allow_html=True)
    if HAS_FOLIUM:
        st_folium(build_geo_map(), height=370, use_container_width=True)
    else:
        st.plotly_chart(build_geo_plotly(), use_container_width=True, config={"displayModeBar":False})
    st.markdown('</div>', unsafe_allow_html=True)

    # ── Active zones legend ───────────────────────────────────────────────────
    st.markdown('<div class="sec">Active Zones</div>', unsafe_allow_html=True)
    z1,z2 = st.columns(2)
    with z1:
        for ev in [e for e in GEO_EVENTS if e["intensity"]=="high"]:
            col=INTENSITY_COL.get(ev["intensity"],"#ffb340")
            st.markdown(f'<div class="geo-ev" style="border-color:{col};color:{col};"><span>⬥</span><div><strong>{ev["label"]}</strong><span>{ev["desc"]}</span></div></div>',unsafe_allow_html=True)
    with z2:
        for ev in [e for e in GEO_EVENTS if e["intensity"]!="high"][:6]:
            col=INTENSITY_COL.get(ev["intensity"],"#ffb340")
            st.markdown(f'<div class="geo-ev" style="border-color:{col};color:{col};"><span>◆</span><div><strong>{ev["label"]}</strong><span>{ev["desc"]}</span></div></div>',unsafe_allow_html=True)

with news_col:

    # ── News tabs ─────────────────────────────────────────────────────────────
    st.markdown('<div class="sec">&#9632; Live News — 3min refresh</div>', unsafe_allow_html=True)
    t_all,t_btc,t_gold,t_geo = st.tabs(["ALL","BTC","GOLD","GEO"])

    def render_news(arts, n=16):
        if not arts:
            st.markdown('<div style="font-family:Share Tech Mono;font-size:0.56rem;color:#252540;">No articles</div>',unsafe_allow_html=True)
            return
        for a in arts[:n]:
            s=a["sentiment"]
            if s>0.15:    cc,sv="bull",f"+{s:.2f}"
            elif s<-0.15: cc,sv="bear",f"{s:.2f}"
            else:         cc,sv="warn",f"{s:.2f}"
            sc_cls="ns-b" if cc=="bull" else "ns-r" if cc=="bear" else "ns-n"
            age=int((datetime.utcnow()-a["pub"]).total_seconds()//60)
            age_s=f"{age}m" if age<60 else f"{age//60}h"
            geo_t  =f'<span style="color:#ff4466;font-size:0.44rem;margin-left:0.16rem;">GEO</span>'  if a["geo_rel"]>2 else ""
            gold_t =f'<span style="color:#f0d060;font-size:0.44rem;margin-left:0.16rem;">GOLD</span>' if a["gold_rel"]>1 else ""
            st.markdown(f"""
<div class="nc {cc}">
  <div class="nc-hdr">
    <span style="color:#9090b8;">{a['source']}{geo_t}{gold_t}</span>
    <span style="display:flex;align-items:center;gap:0.22rem;">
      <span style="color:#484868;">{age_s}</span>
      <span class="{sc_cls}" style="font-size:0.46rem;padding:0.03rem 0.2rem;background:rgba(255,255,255,0.05);border-radius:2px;">{sv}</span>
    </span>
  </div>
  <div class="nc-title">{a['title']}</div>
</div>""", unsafe_allow_html=True)

    with t_all:  render_news(articles)
    with t_btc:  render_news([a for a in articles if a["btc_rel"]>0])
    with t_gold: render_news([a for a in articles if a["gold_rel"]>0])
    with t_geo:  render_news([a for a in articles if a["geo_rel"]>1])

    st.markdown('<div class="gl"></div>', unsafe_allow_html=True)

    # ── Outlook ───────────────────────────────────────────────────────────────
    st.markdown('<div class="sec">Outlook Scenarios</div>', unsafe_allow_html=True)
    if df_btc is not None:
        rsi_n=calc_rsi(df_btc["close"]).iloc[-1]
        e20n =calc_ema(df_btc["close"],20).iloc[-1]
        b2=bull_n>bear_n; sc_c="sc-b" if b2 else "sc-r"
        st.markdown(f"""<div class="scenario {sc_c}">
  <div class="sc-t">{'BULLISH' if b2 else 'BEARISH'} BIAS — {bull_n}/{len(btc_signals)} bull signals</div>
  <div class="sc-x">Tech: {ts:+.0f} &nbsp;·&nbsp; News: {ns:+.0f} &nbsp;·&nbsp; Unified: {uni:+.1f}<br>RSI {rsi_n:.1f} &nbsp;·&nbsp; EMA20: {pfmt(e20n,0)}</div>
</div>""", unsafe_allow_html=True)
        if rsi_n>65:
            st.markdown(f'<div class="scenario sc-r"><div class="sc-t">PULLBACK RISK</div><div class="sc-x">RSI {rsi_n:.1f} near overbought. EMA20 {pfmt(e20n,0)} key target.</div></div>',unsafe_allow_html=True)
        elif rsi_n<35:
            st.markdown(f'<div class="scenario sc-b"><div class="sc-t">BOUNCE POTENTIAL</div><div class="sc-x">RSI {rsi_n:.1f} oversold zone. Volume confirm needed.</div></div>',unsafe_allow_html=True)

    st.markdown('<div class="gl"></div>', unsafe_allow_html=True)

    # ── F&G + Order book ──────────────────────────────────────────────────────
    fg_c, ob_c = st.columns(2)
    with fg_c:
        st.markdown('<div class="sec">Fear &amp; Greed</div>', unsafe_allow_html=True)
        if fg_val is not None:
            fc="#ff4466" if fg_val>=75 else "#ffb340" if fg_val>=45 else "#606080" if fg_val>=25 else "#1de9d8"
            circ=2*3.14159*30; dash=fg_val/100*circ
            st.markdown(f"""<div style="text-align:center;padding:0.28rem;">
  <div style="position:relative;width:72px;height:72px;margin:0 auto 0.18rem;">
    <svg width="72" height="72" viewBox="0 0 72 72">
      <circle cx="36" cy="36" r="28" fill="none" stroke="#181826" stroke-width="4"/>
      <circle cx="36" cy="36" r="28" fill="none" stroke="{fc}" stroke-width="4"
        stroke-dasharray="{dash:.1f} {circ:.1f}" stroke-dashoffset="{circ/4:.1f}"
        style="filter:drop-shadow(0 0 4px {fc});"/>
    </svg>
    <div style="position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);font-family:Exo 2,sans-serif;font-size:1.1rem;font-weight:800;color:{fc};">{fg_val}</div>
  </div>
  <div style="font-family:Share Tech Mono;font-size:0.45rem;color:#484868;letter-spacing:0.12em;">{(fg_lbl or '').upper()}</div>
</div>""", unsafe_allow_html=True)
        else:
            st.markdown('<div style="font-family:Share Tech Mono;font-size:0.56rem;color:#252540;">Unavailable</div>',unsafe_allow_html=True)

    with ob_c:
        st.markdown('<div class="sec">Order Book</div>', unsafe_allow_html=True)
        if ob:
            bid_top=ob["bids"][0][0] if ob["bids"] else 0
            ask_top=ob["asks"][0][0] if ob["asks"] else 0
            bid_vol=sum(b[1] for b in ob["bids"][:10])
            ask_vol=sum(a[1] for a in ob["asks"][:10])
            tot_vol=bid_vol+ask_vol; bp=bid_vol/tot_vol*100 if tot_vol>0 else 50
            st.markdown(f"""<div style="font-family:Share Tech Mono;font-size:0.56rem;padding:0.2rem;">
  <div class="stat-row"><span class="stat-l">Best Bid</span><span class="stat-bull">{pfmt(bid_top)}</span></div>
  <div class="stat-row"><span class="stat-l">Best Ask</span><span class="stat-bear">{pfmt(ask_top)}</span></div>
  <div class="stat-row"><span class="stat-l">Spread</span><span class="stat-neu">{pfmt(ask_top-bid_top,2)}</span></div>
  <div style="margin-top:0.22rem;font-size:0.46rem;color:#484868;letter-spacing:0.07em;">BID / ASK DEPTH</div>
  <div style="display:flex;height:5px;border-radius:3px;overflow:hidden;margin-top:0.09rem;">
    <div style="width:{bp:.0f}%;background:#1de9d8;"></div>
    <div style="flex:1;background:#ff4466;"></div>
  </div>
  <div style="display:flex;justify-content:space-between;font-size:0.45rem;margin-top:0.07rem;">
    <span style="color:#1de9d8;">{bp:.0f}%</span>
    <span style="color:#ff4466;">{100-bp:.0f}%</span>
  </div>
</div>""", unsafe_allow_html=True)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown(f"""
<div style="font-family:Share Tech Mono;font-size:0.42rem;color:#181826;
text-align:center;margin-top:0.65rem;padding-top:0.28rem;
border-top:1px solid #101020;letter-spacing:0.09em;">
SITUATION MONITOR &nbsp;·&nbsp; {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC &nbsp;·&nbsp;
CCXT · RSS · ALTERNATIVE.ME &nbsp;·&nbsp; NOT FINANCIAL ADVICE &nbsp;·&nbsp; GEO DATA: CURATED
</div>
""", unsafe_allow_html=True)
