"""Fetch DePIN market + Solana onchain liquidity data from the CoinGecko API.

Writes docs/data/latest.json and docs/data/history.json for the static site.
Standard library only, so it runs anywhere (local machine or GitHub Actions).

Key handling (never hard-code keys):
  COINGECKO_API_KEY   -> Pro/Analyst key  (pro-api.coingecko.com)
  COINGECKO_DEMO_KEY  -> free Demo key    (api.coingecko.com)
  neither             -> public endpoints (slow, rate limited; fine for testing)
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "data"

# Optional local .env (KEY=value lines), or a file named by CG_ENV_FILE kept outside the repo.
# Real environment variables always win.
_env = Path(os.getenv("CG_ENV_FILE", ROOT / ".env"))
if _env.exists():
    for _line in _env.read_text("utf-8").splitlines():
        if "=" in _line and not _line.lstrip().startswith("#"):
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())

PRO_KEY = os.getenv("COINGECKO_API_KEY", "").strip()
DEMO_KEY = os.getenv("COINGECKO_DEMO_KEY", "").strip()

if PRO_KEY:
    BASE, ONCHAIN, HEADERS, PAUSE = ("https://pro-api.coingecko.com/api/v3",
                                     "https://pro-api.coingecko.com/api/v3/onchain",
                                     {"x-cg-pro-api-key": PRO_KEY}, 0.3)
elif DEMO_KEY:
    BASE, ONCHAIN, HEADERS, PAUSE = ("https://api.coingecko.com/api/v3",
                                     "https://api.coingecko.com/api/v3/onchain",
                                     {"x-cg-demo-api-key": DEMO_KEY}, 2.2)
else:
    BASE, ONCHAIN, HEADERS, PAUSE = ("https://api.coingecko.com/api/v3",
                                     "https://api.geckoterminal.com/api/v2",
                                     {}, 6.5)

# What each network physically does. Only projects we are sure about are tagged;
# everything else shows as "Other" rather than guessing.
SECTOR = {
    "helium": "Wireless", "helium-iot": "Wireless", "helium-mobile": "Wireless",
    "xnet-mobile-2": "Wireless", "roam-token": "Wireless", "world-mobile-token": "Wireless",
    "hivemapper": "Mapping", "natix-network": "Mapping",
    "render-token": "Compute", "io": "Compute", "nosana": "Compute", "aethir": "Compute",
    "grass": "Bandwidth & Data", "pipe-network": "Bandwidth & Data",
    "geodnet": "Sensors & GNSS", "onocoy-token": "Sensors & GNSS",
    "weatherxm-network": "Sensors & GNSS", "wingbits": "Sensors & GNSS", "silencio": "Sensors & GNSS",
    "genesysgo-shadow": "Storage",
}

# Tokens whose main chain is Solana although CoinGecko lists another platform first
# (the project moved its token to Solana). Everything else: native = Solana listed first.
MIGRATED_TO_SOLANA = {"render-token", "geodnet"}

def get(url: str, params: dict | None = None, tries: int = 4):
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"accept": "application/json",
                                               "user-agent": "solana-depin-pulse/1.0", **HEADERS})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < tries - 1:
                time.sleep(20 * (attempt + 1))
                continue
            raise
        except urllib.error.URLError:
            if attempt < tries - 1:
                time.sleep(5)
                continue
            raise


def depin_markets() -> list[dict]:
    rows, page = [], 1
    while True:
        batch = get(f"{BASE}/coins/markets", {
            "vs_currency": "usd", "category": "depin", "per_page": 250, "page": page,
            "price_change_percentage": "24h,7d,30d"})
        rows += batch
        if len(batch) < 250:
            return rows
        page += 1
        time.sleep(PAUSE)


def solana_addresses() -> tuple[dict[str, str], set[str]]:
    """Solana mint per coin id, plus the ids whose primary chain is Solana."""
    coins = get(f"{BASE}/coins/list", {"include_platform": "true"})
    addr, native = {}, set()
    for c in coins:
        plats = {k: v for k, v in (c.get("platforms") or {}).items() if v}
        if plats.get("solana"):
            addr[c["id"]] = plats["solana"]
            if next(iter(plats)) == "solana" or c["id"] in MIGRATED_TO_SOLANA:
                native.add(c["id"])
    return addr, native


def solana_liquidity(address: str) -> dict:
    """Top Solana DEX pools for a token (CoinGecko onchain data, network id 'solana')."""
    data = get(f"{ONCHAIN}/networks/solana/tokens/{address}/pools", {"page": 1})
    pools = data.get("data", [])
    liq = vol = 0.0
    dexes: dict[str, float] = {}
    for p in pools:
        a = p["attributes"]
        r = float(a.get("reserve_in_usd") or 0)
        liq += r
        vol += float((a.get("volume_usd") or {}).get("h24") or 0)
        dex = p.get("relationships", {}).get("dex", {}).get("data", {}).get("id", "?")
        dexes[dex] = dexes.get(dex, 0) + r
    top_dex = max(dexes, key=dexes.get) if dexes else None
    return {"liquidity_usd": round(liq, 2), "volume_24h_usd": round(vol, 2),
            "pools": len(pools), "top_dex": top_dex,
            "top_dex_share": round(dexes[top_dex] / liq, 4) if top_dex and liq else None,
            "dex_liquidity": {k: round(v, 2) for k, v in sorted(dexes.items(), key=lambda kv: -kv[1])}}


def holder_stats(address: str) -> dict:
    """Holder count and top-10 share (CoinGecko onchain token info; richest with an Analyst key)."""
    a = get(f"{ONCHAIN}/networks/solana/tokens/{address}/info")["data"]["attributes"]
    h = a.get("holders") or {}
    top10 = (h.get("distribution_percentage") or {}).get("top_10")
    return {"holders": h.get("count"), "top10_pct": round(float(top10), 2) if top10 else None}


def market_cap_history(coin_id: str, days: int = 30) -> tuple[list, list]:
    """Daily market cap and price for the last `days` days."""
    d = get(f"{BASE}/coins/{coin_id}/market_chart", {"vs_currency": "usd", "days": days,
                                                       "interval": "daily"})
    mc = [[int(t), round(v, 2)] for t, v in d.get("market_caps", []) if v is not None]
    px = [[int(t), float(f"{v:.6g}")] for t, v in d.get("prices", []) if v is not None]
    return mc, px


def pct(a: float, b: float) -> float | None:
    return round((a - b) / b * 100, 2) if b else None


NOTE_T = {
    "en": {"share_mv": "Solana-native tokens make up {s:.1f}% of total DePIN market cap, {w} {m:.1f} pts from a week ago.",
           "up": "up", "down": "down", "share": "Solana-native tokens make up {s:.1f}% of total DePIN market cap.",
           "best": "Best 7-day move: {b} ({bc:+.1f}%). Weakest: {w} ({wc:+.1f}%).",
           "thin": "Thin Solana DEX liquidity versus size (under 0.5% of market cap): {n}.",
           "risky": "Concentrated and thinly traded on Solana, the highest exit risk: {n}.", "hold": "top 10 hold {p:.0f}%",
           "sector": "By sector (market-cap weighted), {a} held up best ({ac:+.1f}%) and {b} fell most ({bc:+.1f}%)."},
    "vi": {"share_mv": "Token gốc Solana chiếm {s:.1f}% tổng vốn hoá DePIN, {w} {m:.1f} điểm so với tuần trước.",
           "up": "tăng", "down": "giảm", "share": "Token gốc Solana chiếm {s:.1f}% tổng vốn hoá DePIN.",
           "best": "Tăng tốt nhất 7 ngày: {b} ({bc:+.1f}%). Yếu nhất: {w} ({wc:+.1f}%).",
           "thin": "Thanh khoản DEX trên Solana mỏng so với quy mô (dưới 0,5% vốn hoá): {n}.",
           "risky": "Vừa tập trung sở hữu vừa ít thanh khoản trên Solana, rủi ro thoát hàng cao nhất: {n}.", "hold": "10 ví lớn giữ {p:.0f}%",
           "sector": "Theo ngành (trọng số vốn hoá), {a} giữ giá tốt nhất ({ac:+.1f}%) và {b} giảm mạnh nhất ({bc:+.1f}%)."},
    "zh": {"share_mv": "Solana 原生代币占 DePIN 总市值的 {s:.1f}%，较一周前{w} {m:.1f} 个百分点。",
           "up": "上升", "down": "下降", "share": "Solana 原生代币占 DePIN 总市值的 {s:.1f}%。",
           "best": "7 日涨幅最佳：{b}（{bc:+.1f}%）。最弱：{w}（{wc:+.1f}%）。",
           "thin": "Solana DEX 流动性相对规模偏薄（低于市值 0.5%）：{n}。",
           "risky": "持仓集中且 Solana 链上流动性薄，退出风险最高：{n}。", "hold": "前 10 地址持有 {p:.0f}%",
           "sector": "按板块（市值加权），{a} 表现最稳（{ac:+.1f}%），{b} 跌幅最大（{bc:+.1f}%）。"},
    "es": {"share_mv": "Los tokens nativos de Solana suman el {s:.1f}% de la capitalización DePIN total, {w} {m:.1f} pts frente a hace una semana.",
           "up": "sube", "down": "baja", "share": "Los tokens nativos de Solana suman el {s:.1f}% de la capitalización DePIN total.",
           "best": "Mejor movimiento en 7 días: {b} ({bc:+.1f}%). El más débil: {w} ({wc:+.1f}%).",
           "thin": "Liquidez DEX en Solana escasa frente a su tamaño (menos del 0,5% de la capitalización): {n}.",
           "risky": "Concentrados y con poca liquidez en Solana, el mayor riesgo de salida: {n}.", "hold": "top 10 con {p:.0f}%",
           "sector": "Por sector (ponderado), {a} resistió mejor ({ac:+.1f}%) y {b} cayó más ({bc:+.1f}%)."},
    "ja": {"share_mv": "Solana ネイティブトークンは DePIN 時価総額全体の {s:.1f}%、前週比 {w} {m:.1f} ポイント。",
           "up": "上昇", "down": "低下", "share": "Solana ネイティブトークンは DePIN 時価総額全体の {s:.1f}%。",
           "best": "7 日間で最も好調：{b}（{bc:+.1f}%）。最も弱い：{w}（{wc:+.1f}%）。",
           "thin": "規模に比べ Solana DEX の流動性が薄い（時価総額の 0.5% 未満）：{n}。",
           "risky": "保有が集中し Solana の流動性も薄く、出口リスクが最も高い：{n}。", "hold": "上位 10 が {p:.0f}% 保有",
           "sector": "セクター別（時価総額加重）では {a} が最も堅調（{ac:+.1f}%）、{b} が最も下落（{bc:+.1f}%）。"},
    "ko": {"share_mv": "솔라나 네이티브 토큰은 전체 DePIN 시가총액의 {s:.1f}%로, 일주일 전보다 {m:.1f}%p {w}.",
           "up": "상승", "down": "하락", "share": "솔라나 네이티브 토큰은 전체 DePIN 시가총액의 {s:.1f}%입니다.",
           "best": "7일 최고 상승: {b} ({bc:+.1f}%). 가장 약한 토큰: {w} ({wc:+.1f}%).",
           "thin": "규모 대비 솔라나 DEX 유동성이 얇음(시가총액의 0.5% 미만): {n}.",
           "risky": "보유가 집중되고 솔라나 유동성도 얇아 출구 위험이 가장 높음: {n}.", "hold": "상위 10개가 {p:.0f}% 보유",
           "sector": "섹터별(시가총액 가중)로 {a}가 가장 선방했고({ac:+.1f}%) {b}가 가장 많이 하락했습니다({bc:+.1f}%)."},
}
SECTOR_T = {
    "vi": {"Compute": "Tính toán", "Wireless": "Không dây", "Bandwidth & Data": "Băng thông & dữ liệu",
           "Sensors & GNSS": "Cảm biến & GNSS", "Mapping": "Bản đồ", "Storage": "Lưu trữ", "Other": "Khác"},
    "zh": {"Compute": "算力", "Wireless": "无线网络", "Bandwidth & Data": "带宽与数据",
           "Sensors & GNSS": "传感器与 GNSS", "Mapping": "地图", "Storage": "存储", "Other": "其他"},
    "es": {"Compute": "Cómputo", "Wireless": "Inalámbrico", "Bandwidth & Data": "Ancho de banda y datos",
           "Sensors & GNSS": "Sensores y GNSS", "Mapping": "Mapas", "Storage": "Almacenamiento", "Other": "Otros"},
    "ja": {"Compute": "コンピュート", "Wireless": "ワイヤレス", "Bandwidth & Data": "帯域とデータ",
           "Sensors & GNSS": "センサーと GNSS", "Mapping": "マッピング", "Storage": "ストレージ", "Other": "その他"},
    "ko": {"Compute": "컴퓨팅", "Wireless": "무선", "Bandwidth & Data": "대역폭·데이터",
           "Sensors & GNSS": "센서·GNSS", "Mapping": "지도", "Storage": "스토리지", "Other": "기타"},
}


def build_note(tokens: list[dict], sol_share: float, sol_share_7d_ago: float | None, lang: str = "en") -> list[str]:
    """Weekly note written only from the numbers above (no external claims), in en / vi / zh."""
    T, sec = NOTE_T[lang], SECTOR_T.get(lang, {})
    lines = []
    tokens = [t for t in tokens if t["native"]]
    if sol_share_7d_ago is not None:
        move = sol_share - sol_share_7d_ago
        lines.append(T["share_mv"].format(s=sol_share, w=T["up"] if move > 0 else T["down"], m=abs(move)))
    else:
        lines.append(T["share"].format(s=sol_share))
    # ignore micro caps: a +300% move on a $100K token is noise, not news
    ranked = [t for t in tokens if t["change_7d"] is not None and t["market_cap"] >= 5e6]
    if ranked:
        best = max(ranked, key=lambda t: t["change_7d"])
        worst = min(ranked, key=lambda t: t["change_7d"])
        lines.append(T["best"].format(b=best["name"], bc=best["change_7d"], w=worst["name"], wc=worst["change_7d"]))
    thin = [t for t in tokens if t["liq_to_mcap"] is not None and t["market_cap"] > 20e6
            and t["liq_to_mcap"] < 0.005]
    if thin:
        lines.append(T["thin"].format(n=", ".join(t["name"] for t in sorted(thin, key=lambda t: t["liq_to_mcap"])[:3])))
    risky = [t for t in tokens if t["market_cap"] >= 5e6 and (t.get("top10_pct") or 0) >= 50
             and t["liq_to_mcap"] is not None and t["liq_to_mcap"] < 0.005]
    if risky:
        lines.append(T["risky"].format(n=", ".join(f"{t['name']} ({T['hold'].format(p=t['top10_pct'])})" for t in risky[:3])))
    sectors: dict[str, list[tuple[float, float]]] = {}
    for t in ranked:
        if t["sector"] != "Other":
            sectors.setdefault(t["sector"], []).append((t["change_7d"], t["market_cap"]))
    if len(sectors) >= 2:
        # market-cap weighted, so one small token cannot swing a whole sector
        avg = {s: sum(c * w for c, w in v) / sum(w for _, w in v) for s, v in sectors.items()}
        lead, lag = max(avg, key=avg.get), min(avg, key=avg.get)
        lines.append(T["sector"].format(a=sec.get(lead, lead), ac=avg[lead], b=sec.get(lag, lag), bc=avg[lag]))
    return lines

def sanity_check(markets: list, tokens: list, share: float) -> list[str]:
    """Refuse to publish data that looks broken (API outage, schema change, partial response)."""
    problems = []
    if len(markets) < 50:
        problems.append(f"only {len(markets)} DePIN coins returned")
    if sum(t["native"] for t in tokens) < 10:
        problems.append("fewer than 10 Solana-native tokens")
    if not 1 < share < 90:
        problems.append(f"implausible Solana share {share:.2f}%")
    if any((t["market_cap"] or 0) < 0 or (t["liquidity_usd"] or 0) < 0 for t in tokens):
        problems.append("negative values in data")
    return problems


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    mode = "pro" if PRO_KEY else "demo" if DEMO_KEY else "public"
    print(f"[mode] {mode}")

    markets = depin_markets()
    time.sleep(PAUSE)
    sol_addr, native_ids = solana_addresses()
    total_mcap = sum(m.get("market_cap") or 0 for m in markets)

    tokens = []
    sol = [m for m in markets if m["id"] in sol_addr and (m.get("market_cap") or 0) > 0]
    print(f"[depin] {len(markets)} coins, {len(sol)} with a Solana mint")
    for m in sol:
        time.sleep(PAUSE)
        try:
            liq = solana_liquidity(sol_addr[m["id"]])
        except Exception as e:  # one bad token must not kill the run
            print(f"  ! {m['id']}: {e}")
            liq = {"liquidity_usd": None, "volume_24h_usd": None, "pools": 0,
                   "top_dex": None, "top_dex_share": None, "dex_liquidity": {}}
        try:
            time.sleep(PAUSE)
            hold = holder_stats(sol_addr[m["id"]])
        except Exception as e:
            print(f"  ! holders {m['id']}: {e}")
            hold = {"holders": None, "top10_pct": None}
        mcap = m.get("market_cap") or 0
        tokens.append({
            "id": m["id"], "symbol": m["symbol"].upper(), "name": m["name"], "image": m.get("image"),
            "mint": sol_addr[m["id"]], "native": m["id"] in native_ids, "sector": SECTOR.get(m["id"], "Other"),
            "price": m.get("current_price"), "market_cap": mcap,
            "change_7d": m.get("price_change_percentage_7d_in_currency"),
            "change_30d": m.get("price_change_percentage_30d_in_currency"),
            "change_24h": m.get("price_change_percentage_24h_in_currency"),
            "fdv": m.get("fully_diluted_valuation"), "volume_total_24h": m.get("total_volume"),
            "circulating_supply": m.get("circulating_supply"), "total_supply": m.get("total_supply"),
            "max_supply": m.get("max_supply"), "ath": m.get("ath"), "ath_change_pct": m.get("ath_change_percentage"),
            "ath_date": (m.get("ath_date") or "")[:10] or None, "rank": m.get("market_cap_rank"),
            **liq, **hold,
            "liq_to_mcap": round(liq["liquidity_usd"] / mcap, 5) if liq["liquidity_usd"] and mcap else None,
        })
        print(f"  {m['symbol']:>8}  mcap {mcap/1e6:9.1f}M  liq {(liq['liquidity_usd'] or 0)/1e6:7.2f}M")

    tokens.sort(key=lambda t: t["market_cap"], reverse=True)
    sol_mcap = sum(t["market_cap"] for t in tokens if t["native"])
    bridged_mcap = sum(t["market_cap"] for t in tokens if not t["native"])
    sol_share = sol_mcap / total_mcap * 100 if total_mcap else 0

    problems = sanity_check(markets, tokens, sol_share)
    if problems:  # keep yesterday's files instead of publishing garbage
        print("[abort] " + "; ".join(problems))
        return 2

    # 30-day market-cap history for the Solana set (real data, no backfilling by guesswork)
    history: dict[str, list] = {}
    prices: dict[str, list] = {}
    for t in [t for t in tokens if t["native"] and t["market_cap"] >= 250_000][:40]:
        time.sleep(PAUSE)
        try:
            history[t["id"]], prices[t["id"]] = market_cap_history(t["id"])
        except Exception as e:
            print(f"  ! history {t['id']}: {e}")

    # Daily snapshot log -> lets the Solana share chart grow over time
    hist_path = OUT / "history.json"
    log = json.loads(hist_path.read_text("utf-8")) if hist_path.exists() else {"snapshots": []}
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    log["snapshots"] = [s for s in log["snapshots"] if s["date"] != today]
    log["snapshots"].append({"date": today, "depin_mcap": round(total_mcap),
                             "solana_depin_mcap": round(sol_mcap), "solana_share": round(sol_share, 3)})
    log["snapshots"] = sorted(log["snapshots"], key=lambda s: s["date"])[-400:]
    week_ago = [s for s in log["snapshots"]
                if (datetime.fromisoformat(today) - datetime.fromisoformat(s["date"])).days >= 7]
    share_7d = week_ago[-1]["solana_share"] if week_ago else None
    log["market_cap_30d"] = history
    log["price_30d"] = prices
    hist_path.write_text(json.dumps(log, separators=(",", ":")), "utf-8")

    latest = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "CoinGecko API", "mode": mode,
        "depin_total_market_cap": round(total_mcap), "depin_coin_count": len(markets),
        "solana_depin_market_cap": round(sol_mcap), "solana_share_pct": round(sol_share, 3),
        "bridged_on_solana_market_cap": round(bridged_mcap),
        "native_count": sum(t["native"] for t in tokens), "bridged_count": sum(not t["native"] for t in tokens),
        "solana_liquidity_usd": round(sum(t["liquidity_usd"] or 0 for t in tokens)),
        "note": build_note(tokens, sol_share, share_7d),
        "note_i18n": {lang: build_note(tokens, sol_share, share_7d, lang) for lang in NOTE_T},
        "tokens": tokens,
    }
    (OUT / "latest.json").write_text(json.dumps(latest, indent=1), "utf-8")
    print(f"[ok] Solana share {sol_share:.2f}%  ->  {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
