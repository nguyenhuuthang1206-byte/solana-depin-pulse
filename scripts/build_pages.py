"""Build the static pages in docs/ from one shared shell, so nav, HUD, drawer and footer never drift apart.

Run: python scripts/build_pages.py
"""
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
CSP = ("default-src 'self'; script-src 'self' https://cdnjs.cloudflare.com https://cdn.jsdelivr.net; "
       "style-src 'self' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; "
       "img-src 'self' data: https://coin-images.coingecko.com https://assets.coingecko.com; "
       "connect-src 'self' https://solana-rpc.publicnode.com https://api.mainnet-beta.solana.com; "
       "base-uri 'none'; form-action 'none'; object-src 'none'")
CHART = ('<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js" '
         'integrity="sha384-bs/nf9FbdNouRbMiFcrcZfLXYPKiPaGVGplVbv7dLGECccEXDW+S3zjqSKR5ZEaD" crossorigin="anonymous"></script>')
WEB3 = ('<script src="https://cdn.jsdelivr.net/npm/@solana/web3.js@1.95.3/lib/index.iife.min.js" '
        'integrity="sha384-xo1g+ODR6i1cxIVZeALc/apXFHeaJHO1j1whMO3dhtdBChWeaihnDs7UnXs9ch78" crossorigin="anonymous"></script>')
PAGES = [("overview", "index.html"), ("tokens", "tokens.html"), ("sectors", "sectors.html"), ("tools", "tools.html"), ("method", "method.html")]


def shell(page: str, title: str, desc: str, main: str, scripts: list[str]) -> str:
    tabs = "".join(f'<a href="{f}" data-page="{p}" data-i18n="nav.{p}">{p.title()}</a>' for p, f in PAGES)
    return f"""<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{CSP}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta name="theme-color" content="#07090D">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&family=JetBrains+Mono:wght@400;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css">
</head>
<body data-page="{page}">
<nav class="bar" aria-label="Pages">
  <div class="wrap bar-in">
    <a class="brand" href="index.html"><span class="cube" aria-hidden="true"></span>Solana DePIN Pulse</a>
    <div class="tabs mono">{tabs}</div>
    <div class="ctrl">
      <button class="icon-btn" id="b-search" type="button" aria-label="Search"><span aria-hidden="true">⌕</span><span data-i18n="ui.search">Search a token</span><kbd>Ctrl K</kbd></button>
      <label class="lang-wrap"><span aria-hidden="true">🌐</span><select id="lang-sel" class="lang-sel" aria-label="Language"><option value="en">English</option></select></label>
      <button class="icon-btn" id="b-theme" type="button" aria-label="Theme"><span class="theme-ic" aria-hidden="true"></span></button>
    </div>
  </div>
</nav>
<aside class="hud-left" aria-hidden="true">
  <span class="vt mono">SOLANA DEPIN PULSE</span><span class="slashes">////////</span>
  <span class="mono read" id="hud-share">--.-%</span><span class="mono read" id="hud-time">--:--</span>
  <span class="bar-v"><i id="hud-prog"></i></span>
</aside>
<aside class="hud-right" id="hud-right" aria-hidden="true"></aside>
<p id="fail" class="fail" hidden></p>
{main}
<footer class="night foot">
  <div class="wrap foot-in mono small">
    <span><span data-i18n="foot.data">Data: CoinGecko API</span> <a href="https://www.coingecko.com/en/api" target="_blank" rel="noopener noreferrer">coingecko.com/api</a> · <span data-stamp>–</span> UTC</span>
    <span><span data-i18n="foot.nfa">Not financial advice</span> · <a href="https://github.com/nguyenhuuthang1206-byte/solana-depin-pulse" target="_blank" rel="noopener noreferrer">GitHub</a></span>
  </div>
</footer>
<button class="to-top" id="b-top" type="button" aria-label="Back to top" data-i18n-title="ui.top">↑</button>
<div class="drawer" id="drawer" hidden><div class="dpanel" role="dialog" aria-modal="true" aria-label="Token details">
  <button class="icon-btn d-close" id="d-close" type="button" aria-label="Close">✕</button><div id="d-body"></div></div></div>
<div class="palette" id="palette" hidden><div class="pal-box" role="dialog" aria-label="Search tokens">
  <input id="pal-input" type="text" data-i18n-ph="ui.search" placeholder="Search a token" autocomplete="off" spellcheck="false" maxlength="40"><ul id="pal-list"></ul></div></div>
{CHART}
{"".join(s + chr(10) for s in scripts)}<script src="i18n.js"></script>
<script src="i18n-extra.js"></script>
<script src="i18n-coin.js"></script>
<script src="core.js"></script>
<script src="{page}.js"></script>
</body>
</html>
"""


def sub_hero(key_k: str, key_h: str, key_p: str, label: str) -> str:
    return f"""<header id="top" class="hero sub night" data-label="{label}">
  <div class="wrap hero-in">
    <p class="crumb mono reveal"><a href="index.html">Solana DePIN Pulse</a> / <span data-i18n="{key_k}"></span></p>
    <p class="eyebrow mono reveal"><span class="live"></span><span data-i18n="ui.live">Live · updated</span> <span data-stamp>–</span> UTC</p>
    <h1 class="reveal" data-i18n="{key_h}"></h1>
    <p class="lede reveal" data-i18n="{key_p}"></p>
  </div>
</header>"""


OVERVIEW = """<header id="top" class="hero night" data-label="nav.overview">
  <div class="floor" aria-hidden="true"></div>
  <div class="wrap hero-in hero-split">
   <div class="hero-main">
    <p class="metabar mono reveal"><span>SOLANA DEPIN PULSE</span><span id="meta-n">–</span><span>COINGECKO API</span></p>
    <p class="eyebrow mono reveal"><span class="live"></span><span data-i18n="ui.live">Live · updated</span> <span data-stamp>–</span> UTC</p>
    <h1 class="reveal" data-i18n-html="hero.title"></h1>
    <p class="lede reveal" data-i18n="hero.lede"></p>
   </div>
   <aside class="spot reveal" aria-labelledby="spot-h">
     <p class="spot-h"><b id="spot-h" class="mono" data-i18n="spot.h">Largest Solana-native</b><span class="mono" data-i18n="spot.s"></span></p>
     <div class="spot-list" id="spot"></div>
   </aside>
    <div class="stats reveal hero-stats">
      <div class="stat"><span class="mono label" data-i18n="hero.s1"></span><span class="num" data-count="share" data-fmt="pct">–</span><span class="mono note" id="share-note"></span></div>
      <div class="stat prize"><span class="mono label" data-i18n="hero.s2"></span><span class="num" data-count="native">–</span><span class="mono note" id="native-note"></span></div>
      <div class="stat"><span class="mono label" data-i18n="hero.s3"></span><span class="num" data-count="liq">–</span><span class="mono note" id="liq-note"></span></div>
    </div>
    <a class="scroll-cue mono" href="#week" data-i18n="hero.scroll">Scroll</a>
  </div>
</header>
<section id="week" class="paper" data-label="week.k">
  <div class="wrap">
    <div class="frame reveal"><p class="eyebrow mono" data-i18n="week.k"></p><h2 data-i18n="week.h"></h2></div>
    <ol id="note" class="note-list stagger"></ol>
  </div>
</section>
<section id="stack" class="night stack" data-label="stack.k">
  <div class="stack-pin">
    <div class="wrap stack-in">
      <div class="stack-copy">
        <p class="eyebrow mono" data-i18n="stack.k"></p>
        <h2 data-i18n="stack.h"></h2>
        <p class="lede" id="stack-cap"></p>
        <div class="steps" id="steps"><i></i><i></i><i></i><i></i></div>
      </div>
      <div class="layers" id="layers">
        <div class="layer l1"><span class="mono k" data-i18n="ly.1"></span><b id="ly1">–</b><span class="mono s">CoinGecko DePIN category</span></div>
        <div class="layer l2"><span class="mono k" data-i18n="ly.2"></span><b id="ly2">–</b><span class="mono s" id="ly2s"></span></div>
        <div class="layer l3"><span class="mono k" data-i18n="ly.3"></span><b id="ly3">–</b><span class="mono s" id="ly3s"></span></div>
        <div class="layer l4"><span class="mono k" data-i18n="ly.4"></span><b id="ly4">–</b><span class="mono s">median · native &gt; $5M</span></div>
      </div>
    </div>
  </div>
</section>
<section id="venues" class="paper" data-label="venue.k">
  <div class="wrap two">
    <div>
      <div class="frame reveal"><p class="eyebrow mono" data-i18n="venue.k"></p><h2 data-i18n="venue.h"></h2></div>
      <p class="lede reveal" data-i18n="venue.p"></p>
      <div class="venue-stats stagger" id="venue-stats"></div>
    </div>
    <div class="reveal"><div class="venue-bars" id="venue-bars"></div></div>
  </div>
</section>
<section id="charts" class="night" data-label="chart.k">
  <div class="wrap">
    <div class="frame reveal"><p class="eyebrow mono" data-i18n="chart.k"></p><h2 data-i18n="chart.h"></h2></div>
    <p class="lede reveal" data-i18n="chart.p"></p>
    <div class="chart-box reveal"><div class="chart-h"><canvas id="c-mcap" role="img" aria-label="30 days, rebased to 100"></canvas></div><div class="legend" id="legend"></div></div>
  </div>
</section>
<section id="explore" class="paper" data-label="explore.k">
  <div class="wrap">
    <div class="frame reveal"><p class="eyebrow mono" data-i18n="explore.k"></p><h2 data-i18n="explore.h"></h2></div>
    <div class="cta-grid stagger">
      <a class="cta" href="tokens.html"><span class="mono k" data-i18n="nav.tokens"></span><b id="cta-tokens">–</b><span data-i18n="cta.tokens"></span><span class="logos" id="logos-1"></span></a>
      <a class="cta" href="sectors.html"><span class="mono k" data-i18n="nav.sectors"></span><b id="cta-sectors">–</b><span data-i18n="cta.sectors"></span><span class="logos" id="logos-2"></span></a>
      <a class="cta" href="tools.html"><span class="mono k" data-i18n="nav.tools"></span><b>Wallet · Compare</b><span data-i18n="cta.tools"></span></a>
      <a class="cta" href="method.html"><span class="mono k" data-i18n="nav.method"></span><b>Data &amp; trust</b><span data-i18n="cta.method"></span></a>
    </div>
  </div>
</section>"""

TOKENS = sub_hero("nav.tokens", "tok.h", "tok.p", "nav.tokens") + """
<section id="list" class="paper" data-label="tok.k">
  <div class="wrap">
    <div class="toolbar">
      <label class="search"><span aria-hidden="true">⌕</span><input id="q" type="search" data-i18n-ph="ui.search" placeholder="Search a token" maxlength="40" autocomplete="off"></label>
      <div class="seg" role="group"><button type="button" data-view="table" data-i18n="tok.table">Table</button><button type="button" data-view="cards" data-i18n="tok.cards">Cards</button></div>
      <label class="check"><input type="checkbox" id="cb-bridged"> <span data-i18n="tok.bridged"></span></label>
      <button class="icon-btn" type="button" id="b-csv" data-i18n="tok.csv">Download CSV</button>
    </div>
    <div class="chips" id="chips"></div>
    <p class="mono muted small" id="count"></p>
    <div class="tok-grid" id="grid"></div>
    <div class="tablewrap" id="tablewrap" hidden><table id="tbl"><thead><tr>
      <th data-k="name" data-i18n="col.token"></th><th data-k="sector" data-i18n="col.sector"></th><th data-k="price" class="r" data-i18n="col.price"></th>
      <th data-k="market_cap" class="r" data-i18n="col.mcap"></th><th data-k="change_7d" class="r" data-i18n="col.7d"></th><th data-k="change_30d" class="r" data-i18n="col.30d"></th>
      <th data-k="spark">30d</th><th data-k="liquidity_usd" class="r" data-i18n="col.liq"></th><th data-k="liq_to_mcap" data-i18n="col.cov"></th>
      <th data-k="turnover" class="r" data-i18n="col.turn"></th><th data-k="holders" class="r" data-i18n="col.holders"></th><th data-k="top10_pct" class="r" data-i18n="col.top10"></th>
    </tr></thead><tbody></tbody></table></div>
  </div>
</section>"""

SECTORS = sub_hero("nav.sectors", "sec.h", "sec.p", "nav.sectors") + """
<div id="scenes"></div>"""

TOOLS = sub_hero("nav.tools", "tools.h", "cta.tools", "nav.tools") + """
<section id="t-wallet" class="paper" data-label="w.h">
  <div class="wrap tools-grid">
    <div class="tool wide reveal">
      <h3 data-i18n="w.h"></h3><p data-i18n="w.p"></p>
      <div class="row">
        <button id="b-connect" class="btn" type="button" data-i18n="w.connect"></button>
        <input id="i-addr" class="field mono" data-i18n-ph="w.ph" spellcheck="false" autocomplete="off" maxlength="44" aria-label="Solana address">
        <button id="b-check" class="btn ghost-btn" type="button" data-i18n="w.check"></button>
      </div>
      <div id="wallet-out" class="wallet-out" aria-live="polite"></div>
    </div>
    <div class="tool reveal" id="t-compare" data-label="cmp.h">
      <h3 data-i18n="cmp.h"></h3><p data-i18n="cmp.p"></p>
      <div class="row"><select id="cmp-a" aria-label="Token A"></select><select id="cmp-b" aria-label="Token B"></select></div>
      <div class="chart-h short"><canvas id="c-cmp" role="img" aria-label="Comparison"></canvas></div>
      <div class="dgrid" id="cmp-grid"></div>
    </div>
    <div class="tool reveal" id="t-embed" data-label="emb.h">
      <h3 data-i18n="emb.h"></h3><p data-i18n="emb.p"></p>
      <select id="s-embed" aria-label="Token for embed"></select>
      <pre id="embed-code" class="mono"></pre>
      <div class="row"><button class="icon-btn" type="button" id="b-copy-embed" data-i18n="d.copy">Copy</button></div>
    </div>
  </div>
</section>"""

METHOD = sub_hero("nav.method", "m.h", "cta.method", "nav.method") + """
<section id="m-body" class="paper" data-label="m.k">
  <div class="wrap prose">
    <div class="pipe stagger">
      <div><b>1 · Collect</b><span>GitHub Actions runs daily at 01:15 UTC and calls CoinGecko API with a key kept in GitHub Secrets.</span></div>
      <div><b>2 · Check</b><span>A sanity gate refuses to publish if coins, Solana tokens or shares look wrong. Unit tests run before commit.</span></div>
      <div><b>3 · Publish</b><span>Plain JSON is committed to the repo and served by GitHub Pages' CDN.</span></div>
      <div><b>4 · Read</b><span>The browser only reads that JSON. Wallet reads go straight to Solana RPC, read-only.</span></div>
    </div>
    <h3>Definitions</h3>
    <ul>
      <li><b>Solana-native</b>: Solana is the first platform CoinGecko lists for the token, or the project moved its main token to Solana (Render, GEODNET). Tokens that only have a bridged mint on Solana are counted separately.</li>
      <li><b>Liquidity coverage</b>: reserves in the token's top 20 Solana DEX pools (both sides, as CoinGecko reports them) ÷ market cap. Under 0.5% is flagged.</li>
      <li><b>Turnover</b>: Solana DEX volume in 24h ÷ that liquidity. High turnover with thin liquidity means price moves easily.</li>
      <li><b>Top 10 hold</b>: share of supply in the ten largest Solana wallets. Includes treasuries, exchanges and pools, so read it as an upper bound of concentration.</li>
      <li><b>Exit risk</b>: market cap over $5M, top 10 hold at least 50% and coverage under 0.5%.</li>
      <li><b>Weekly note</b>: generated from the numbers on this site only, in six languages. No outside claims.</li>
    </ul>
    <h3>CoinGecko API endpoints</h3>
    <div class="tablewrap"><table class="mtable"><thead><tr><th>Endpoint</th><th>Used for</th></tr></thead><tbody>
      <tr><td><code>/coins/markets?category=depin</code></td><td>Every DePIN token: price, market cap, FDV, supply, ATH, 24h / 7d / 30d change, volume</td></tr>
      <tr><td><code>/coins/list?include_platform=true</code></td><td>Which tokens have a Solana mint, and which chain is primary</td></tr>
      <tr><td><code>/onchain/networks/solana/tokens/{mint}/pools</code></td><td>Top Solana DEX pools: reserves, 24h volume, DEX</td></tr>
      <tr><td><code>/onchain/networks/solana/tokens/{mint}/info</code></td><td>Holder count and top 10 share (Analyst plan)</td></tr>
      <tr><td><code>/coins/{id}/market_chart?days=30</code></td><td>30-day market cap and price history</td></tr>
    </tbody></table></div>
    <h3>Security</h3>
    <ul>
      <li>No API key in the browser; strict Content-Security-Policy; Subresource Integrity on CDN scripts; no inline scripts or styles.</li>
      <li>Every string from the data is escaped; logo URLs are allow-listed; mint addresses validated. A poisoned data file renders as plain text.</li>
      <li>Wallet tools never sign and never store addresses. Watchlist, language and theme are kept only in your own browser.</li>
    </ul>
    <h3>Known limits</h3>
    <ul>
      <li>Liquidity counts Solana DEX pools only. Tokens that trade mostly on centralised exchanges or other chains look thin here by design.</li>
      <li>Sector tags are manual and deliberately conservative.</li>
      <li>Tokens CoinGecko lists with a placeholder supply (under 100 units) are hidden from tables, since their price and market cap are not meaningful.</li>
      <li>Not financial advice.</li>
    </ul>
  </div>
</section>"""

COIN = """<header id="top" class="hero sub coin-hero night" data-label="c.k">
  <div class="floor" aria-hidden="true"></div>
  <div class="wrap hero-in">
    <div class="c-top reveal">
      <p class="crumb mono"><a href="index.html">Solana DePIN Pulse</a> / <a href="tokens.html" data-i18n="nav.tokens">Tokens</a> / <span id="c-crumb"></span></p>
      <div class="c-nav" id="c-nav"></div>
    </div>
    <p class="eyebrow mono reveal"><span class="live"></span><span data-i18n="ui.live">Daily snapshot ·</span> <span data-stamp>–</span> UTC</p>
    <p id="c-missing" class="fail-inline mono" hidden data-i18n="c.notfound"></p>
    <div class="c-head reveal" id="c-head"></div>
    <div class="kpis reveal" id="c-kpis"></div>
  </div>
</header>
<section id="c-chart-s" class="night tight" data-label="c.chart">
  <div class="wrap">
    <div class="chart-box reveal">
      <p class="mono small muted c-ct" data-i18n="c.chart"></p>
      <div class="dtabs" id="c-tabs"><button type="button" data-m="mc" data-i18n="d.mc"></button><button type="button" data-m="px" data-i18n="d.px"></button><button type="button" data-m="vs" data-i18n="c.vs"></button></div>
      <p class="mono small muted" id="c-vsnote" data-i18n="c.vsnote" hidden></p>
      <div class="chart-h" id="c-chart"></div>
    </div>
  </div>
</section>
<section id="c-profile-s" class="paper" data-label="c.market">
  <div class="wrap">
    <p id="c-verdict" class="verdict mono reveal"></p>
    <div class="ppanels stagger" id="c-profile"></div>
    <h4 class="mono c-sub" data-i18n="d.mint"></h4>
    <div class="mint" id="c-mint"></div>
    <p class="dlinks mono" id="c-links"></p>
  </div>
</section>
<section id="c-ranks-s" class="night" data-label="c.ranks">
  <div class="wrap">
    <div class="frame reveal"><p class="eyebrow mono" data-i18n="c.ranks"></p><h2 data-i18n="c.ranksp"></h2></div>
    <div class="ranks stagger" id="c-ranks"></div>
  </div>
</section>
<section id="c-peers-wrap" class="paper" data-label="c.peers">
  <div class="wrap">
    <div class="frame reveal"><p class="eyebrow mono" data-i18n="c.peers"></p><h2 id="c-peers-h"></h2></div>
    <div class="peers stagger" id="c-peers"></div>
  </div>
</section>"""

DESC = "How much of the DePIN market really lives on Solana, how much DEX liquidity stands behind it, and who holds it. Updated daily from CoinGecko API."
OUT = {
    "index.html": shell("overview", "Solana DePIN Pulse", DESC, OVERVIEW, []),
    "tokens.html": shell("tokens", "Tokens · Solana DePIN Pulse", DESC, TOKENS, []),
    "sectors.html": shell("sectors", "Sectors · Solana DePIN Pulse", DESC, SECTORS, []),
    "tools.html": shell("tools", "Tools · Solana DePIN Pulse", DESC, TOOLS, [WEB3]),
    "coin.html": shell("coin", "Token profile · Solana DePIN Pulse", DESC, COIN, []),
    "method.html": shell("method", "Method · Solana DePIN Pulse", DESC, METHOD, []),
}
if __name__ == "__main__":
    for name, html in OUT.items():
        (DOCS / name).write_text(html, "utf-8")
        print("wrote", name, len(html))
