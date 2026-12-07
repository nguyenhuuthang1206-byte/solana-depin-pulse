# Solana DePIN Pulse

**How much of the DePIN market lives on Solana, how much real DEX liquidity stands behind it, and what moved this week.**

Live: https://nguyenhuuthang1206-byte.github.io/solana-depin-pulse/ · Demo video (2:29): https://youtu.be/rV6t82aK3Sk

DePIN dashboards usually stop at price and market cap. As a hardware engineer I care about a different question:
if a network's token is worth $500M, how much of that could actually be sold onchain? This dashboard puts market cap
next to the liquidity in Solana DEX pools, flags tokens where coverage is thin, and writes a short weekly note from the numbers.

Built for the *Long Tail* hackathon (Analytics, Data & Media track). All code in this repo was written from 1 Dec 2026.

## Pages
| Page | What you get |
|---|---|
| **Overview** | Solana-native share, the four-layer "exploded" view from market cap down to exit liquidity, DEX venue split, 30-day rebased chart, weekly note |
| **Tokens** | Searchable explorer (cards or table) with 30-day sparklines, coverage, turnover, holders, top-10 share, sector filters, watchlist and CSV export |
| **Sectors** | One scene per hardware sector: share, weighted 7-day move, liquidity and members |
| **Tools** | Wallet exposure checker (read-only), side-by-side compare of two tokens, embed code for live charts |
| **Method** | Pipeline, definitions, every CoinGecko endpoint used, security and known limits |

Click any token anywhere (chart line, legend, card, row, sector, wallet result) to open its profile: 30-day market-cap and price chart, price, 24h/7d/30d, market cap, FDV, volume, Solana DEX liquidity and volume, coverage, turnover, holders, top-10 share, supply, ATH, liquidity split by DEX, mint with copy, watchlist, share link (`#coin=<id>`) and links to CoinGecko, Solscan and GeckoTerminal.

UI in **English (default), 中文, Español, 日本語, 한국어, Tiếng Việt** — the weekly note is generated in all six. Light and dark themes. `Ctrl/⌘ + K` opens token search.

## What it shows
- **Solana's share of the DePIN sector** – market cap of Solana-native DePIN tokens vs. the whole CoinGecko DePIN category, logged daily. Tokens that are only bridged to Solana (their main chain is elsewhere) are counted separately so they do not inflate the share.
- **Liquidity coverage** – liquidity in each token's top 20 Solana DEX pools (pool reserves, both sides, as CoinGecko reports them) ÷ market cap. Under 0.5% is flagged.
- **Exit risk** – tokens where the ten largest wallets hold at least half the supply *and* Solana DEX coverage is under 0.5% are called out in the weekly note.
- **Sector view** – what the network physically does (wireless, mapping, compute, sensors, storage, bandwidth). Only projects I could tag with confidence are tagged; the rest are "Other".
- **30-day market-cap chart** for the largest Solana DePIN tokens.
- **Weekly note** – 3–4 plain sentences generated only from the data on the page (no outside claims).
- **Wallet exposure** – connect Phantom or paste an address to see which DePIN tokens a wallet holds and how liquid they are. Read-only, nothing is signed.
- **Embeddable charts** – `embed.html?id=<coingecko-id>` gives a live iframe for blogs and newsletters.

## How CoinGecko API is used
| Endpoint | Used for |
|---|---|
| `/coins/markets?category=depin` | Every DePIN token: price, market cap, 7d / 30d change |
| `/coins/list?include_platform=true` | Which DePIN tokens have a Solana mint |
| `/onchain/networks/solana/tokens/{mint}/pools` | Top Solana DEX pools per token: reserves, 24h volume, DEX |
| `/onchain/networks/solana/tokens/{mint}/info` | Holder count and share held by the top 10 wallets (Analyst plan) |
| `/coins/{id}/market_chart?days=30` | 30-day market-cap history |

Data is attributed on every page and embed, following the CoinGecko attribution guide.

## How Solana is used
- **Solana onchain data**: liquidity, volume and DEX breakdown come from Solana pools (network id `solana`).
- **Wallet connection**: Phantom connect + `getTokenAccountsByOwner` on Solana mainnet RPC (SPL Token and Token-2022) to read a wallet's DePIN holdings.

## Architecture
```
GitHub Actions (daily cron) ── scripts/fetch_data.py ──> docs/data/latest.json, history.json
                                   │ COINGECKO_API_KEY from repo secret
GitHub Pages (docs/) ── 6 pages + core.js / page scripts + Chart.js ──> reads the JSON, no key in the browser
                     └─ Phantom / Solana RPC for the wallet panel
```
The API key only lives in GitHub Secrets. The browser only ever sees the generated JSON.

## Security & reliability
- **No secrets in the browser.** The CoinGecko key lives in GitHub Secrets; the site only reads generated JSON.
- **Strict Content-Security-Policy** (scripts only from self + two pinned CDNs, images only from CoinGecko, RPC calls only to two Solana endpoints), **Subresource Integrity** on both CDN scripts, no inline scripts or styles.
- **All API strings are escaped** before rendering; logo URLs are allow-listed; mints are validated. A poisoned data file (HTML/JS in names, notes and image URLs) renders as plain text in testing.
- **Data sanity gate:** the daily job refuses to publish if the API returns too few coins, too few Solana tokens or impossible values, and unit tests run before every data commit.
- **Wallet panel is read-only:** no signing, no storage; requests time out after 12 s and fall back to a second RPC.
- **Load:** static files on GitHub Pages CDN, about 100 KB per visit. A 400-request / 40-concurrent test returned 0 errors, p95 under 0.5 s.

## Run it yourself
```bash
git clone https://github.com/nguyenhuuthang1206-byte/solana-depin-pulse
cd solana-depin-pulse
cp .env.example .env          # add your CoinGecko key (optional – public endpoints work, just slower and without holder data)
python scripts/fetch_data.py  # Python 3.10+, standard library only
python -m http.server -d docs 8000
# open http://localhost:8000
```
For the hosted version: add `COINGECKO_API_KEY` under *Settings → Secrets → Actions*, enable Pages from `main /docs`,
and run the *Update data* workflow once.

## Screenshots
| Overview | Token profile |
|---|---|
| ![Overview: Solana-native share, largest tokens, key numbers](docs/img/overview.png) | ![Token profile: price, KPIs, 30-day chart with sector comparison](docs/img/coin.png) |
| **Tokens** | **Sectors** |
| ![Token explorer table with liquidity coverage and holder concentration](docs/img/tokens.png) | ![Sector scene: share, weighted 7-day move, members](docs/img/sectors.png) |

## Limits
- Liquidity counts the top 20 pools per token on Solana only; tokens with most liquidity on CEXs or other chains will look thin here. That is the point, but read it as "onchain exit liquidity on Solana", not total liquidity.
- Sector tags are manual and deliberately conservative.
- "Native" = Solana is the first platform CoinGecko lists for the token. Render and GEODNET are treated as native because both projects moved their main token to Solana; see `MIGRATED_TO_SOLANA` in `scripts/fetch_data.py`. Corrections welcome.
- Not financial advice.

## License
MIT
