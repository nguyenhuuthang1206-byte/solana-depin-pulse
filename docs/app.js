// Solana DePIN Pulse – front end. Reads data/latest.json + data/history.json
// produced by scripts/fetch_data.py (CoinGecko API). No API key ever reaches the browser.
const TOKEN_PROGRAMS = ["TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA",
                        "TokenzQdBNbLqP5VEhdkAS6EPFLC1PE6a4mNmY3X9hS"];
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
let DATA, HIST, sortKey = "market_cap", sortDir = -1;

const usd = v => v == null ? "–" :
  v >= 1e9 ? "$" + (v / 1e9).toFixed(2) + "B" :
  v >= 1e6 ? "$" + (v / 1e6).toFixed(1) + "M" :
  v >= 1e3 ? "$" + (v / 1e3).toFixed(1) + "K" : "$" + v.toFixed(2);
const price = v => v == null ? "–" : v >= 1 ? "$" + v.toFixed(2) : "$" + v.toPrecision(3);
const pct = v => v == null ? "–" : (v > 0 ? "+" : "") + v.toFixed(1) + "%";
const cls = v => v == null ? "" : v >= 0 ? "up" : "down";

async function load() {
  const [a, b] = await Promise.all([fetch("data/latest.json"), fetch("data/history.json")]);
  DATA = await a.json(); HIST = await b.json();
  const t = new Date(DATA.generated_at);
  document.getElementById("stamp").textContent =
    "Updated " + t.toISOString().slice(0, 16).replace("T", " ") + " UTC · source: CoinGecko API";
  document.getElementById("k-share").textContent = DATA.solana_share_pct.toFixed(1) + "%";
  document.getElementById("k-sol").textContent = usd(DATA.solana_depin_market_cap);
  document.getElementById("k-total").textContent = DATA.depin_coin_count + " · " + usd(DATA.depin_total_market_cap);
  document.getElementById("k-liq").textContent = usd(DATA.solana_liquidity_usd);
  document.getElementById("k-bridged").textContent =
    `${DATA.native_count} native · +${usd(DATA.bridged_on_solana_market_cap)} in ${DATA.bridged_count} bridged tokens`;
  document.getElementById("cb-bridged").onchange = table;
  document.getElementById("note").innerHTML = DATA.note.map(l => `<li>${l}</li>`).join("");
  table(); charts(); embedPicker();
}

function table() {
  const withBridged = document.getElementById("cb-bridged").checked;
  const rows = DATA.tokens.filter(t => t.market_cap >= 250000 && (withBridged || t.native)).sort((x, y) => {
    const a = x[sortKey], b = y[sortKey];
    if (a == null) return 1; if (b == null) return -1;
    return (typeof a === "string" ? a.localeCompare(b) : a - b) * sortDir;
  });
  document.querySelector("#tbl tbody").innerHTML = rows.map(t => `<tr>
    <td>${t.image ? `<img src="${t.image}" alt="">` : ""}${t.name} <span class="muted">${t.symbol}${t.native ? "" : " · bridged"}</span></td>
    <td>${t.sector}</td>
    <td class="r">${price(t.price)}</td>
    <td class="r">${usd(t.market_cap)}</td>
    <td class="r ${cls(t.change_7d)}">${pct(t.change_7d)}</td>
    <td class="r ${cls(t.change_30d)}">${pct(t.change_30d)}</td>
    <td class="r">${usd(t.liquidity_usd)}</td>
    <td class="r ${t.liq_to_mcap != null && t.liq_to_mcap < 0.005 ? "flag" : ""}">${
      t.liq_to_mcap == null ? "–" : (t.liq_to_mcap * 100).toFixed(2) + "%"}</td>
    <td class="r">${t.holders == null ? "–" : t.holders.toLocaleString("en-US")}</td>
    <td class="r ${t.top10_pct >= 50 ? "flag" : ""}">${t.top10_pct == null ? "–" : t.top10_pct.toFixed(1) + "%"}</td>
    <td>${t.top_dex ?? "–"}${t.top_dex_share ? ` <span class="muted">${Math.round(t.top_dex_share * 100)}%</span>` : ""}</td>
  </tr>`).join("");
  document.querySelectorAll("#tbl th").forEach(th =>
    th.classList.toggle("sorted", th.dataset.k === sortKey));
}
document.querySelectorAll("#tbl th").forEach(th => th.addEventListener("click", () => {
  sortDir = th.dataset.k === sortKey ? -sortDir : (th.dataset.k === "name" || th.dataset.k === "sector" ? 1 : -1);
  sortKey = th.dataset.k; table();
}));

function charts() {
  const ink = css("--muted"), line = css("--line"), accent = css("--accent");
  Chart.defaults.color = ink; Chart.defaults.borderColor = line;
  Chart.defaults.font.family = '"Be Vietnam Pro", sans-serif';
  const top = DATA.tokens.filter(t => t.native && HIST.market_cap_30d[t.id]).slice(0, 6);
  const greys = ["#8A847A", "#A49E94", "#6B665E", "#BDB7AD", "#57534D"];
  new Chart(document.getElementById("c-mcap"), {
    type: "line",
    data: { datasets: top.map((t, i) => ({
      label: t.symbol,
      data: HIST.market_cap_30d[t.id].map(([x, y]) => ({ x, y })),
      borderColor: i === 0 ? accent : greys[(i - 1) % greys.length],
      borderWidth: i === 0 ? 2.5 : 1.5, pointRadius: 0, tension: 0.2 })) },
    options: { responsive: true, interaction: { mode: "index", intersect: false },
      scales: { x: { type: "linear", ticks: { callback: v => new Date(v).toISOString().slice(5, 10), maxTicksLimit: 6 } },
                y: { ticks: { callback: v => usd(v) } } },
      plugins: { legend: { position: "bottom", labels: { boxWidth: 12 } },
                 tooltip: { callbacks: { title: i => new Date(i[0].parsed.x).toISOString().slice(0, 10),
                                         label: c => `${c.dataset.label}: ${usd(c.parsed.y)}` } } } }
  });
  const sec = {};
  DATA.tokens.filter(t => t.native).forEach(t => sec[t.sector] = (sec[t.sector] || 0) + t.market_cap);
  const names = Object.keys(sec).sort((a, b) => sec[b] - sec[a]);
  new Chart(document.getElementById("c-sector"), {
    type: "bar",
    data: { labels: names, datasets: [{ data: names.map(n => sec[n] / DATA.solana_depin_market_cap * 100),
      backgroundColor: names.map((n, i) => i === 0 ? accent : "#A49E94") }] },
    options: { indexAxis: "y", responsive: true, layout: { padding: { left: 4 } },
      scales: { x: { ticks: { callback: v => v + "%" } }, y: { ticks: { autoSkip: false, font: { size: 12 } }, afterFit: s => { s.width = Math.max(s.width, 120); } } },
      plugins: { legend: { display: false },
                 tooltip: { callbacks: { label: c => `${c.parsed.x.toFixed(1)}% · ${usd(sec[c.label])}` } } } }
  });
}

function embedPicker() {
  const s = document.getElementById("s-embed");
  s.innerHTML = DATA.tokens.filter(t => HIST.market_cap_30d[t.id])
    .map(t => `<option value="${t.id}">${t.name} (${t.symbol})</option>`).join("");
  const show = () => {
    const base = location.href.replace(/[^/]*$/, "");
    document.getElementById("embed-code").textContent =
      `<iframe src="${base}embed.html?id=${s.value}" width="480" height="260" style="border:0" loading="lazy"></iframe>`;
  };
  s.onchange = show; show();
}

// ---- wallet exposure (read-only) -------------------------------------------------
// Free public RPCs block "list every token of a wallet" calls, so we derive the wallet's
// associated token account for each tracked mint and read them in one getMultipleAccounts call.
const RPCS = ["https://solana-rpc.publicnode.com", "https://api.mainnet-beta.solana.com"];
const ATA_PROGRAM = "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL";
async function rpc(method, params) {
  let last;
  for (const url of RPCS) {
    try {
      const r = await fetch(url, { method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) });
      const j = await r.json();
      if (j.error) throw new Error(j.error.message);
      return j.result;
    } catch (e) { last = e; }
  }
  throw last;
}
function ata(owner, mint, program) {
  const { PublicKey } = solanaWeb3;
  return PublicKey.findProgramAddressSync(
    [new PublicKey(owner).toBuffer(), new PublicKey(program).toBuffer(), new PublicKey(mint).toBuffer()],
    new PublicKey(ATA_PROGRAM))[0].toBase58();
}
async function exposure(addr) {
  const out = document.getElementById("wallet-out");
  out.textContent = "Reading token accounts…";
  try {
    const pairs = [];
    for (const t of DATA.tokens) for (const p of TOKEN_PROGRAMS) pairs.push({ t, key: ata(addr, t.mint, p) });
    const held = {};
    for (let i = 0; i < pairs.length; i += 10) {   // free RPC allows 10 accounts per call
      const chunk = pairs.slice(i, i + 10);
      out.textContent = `Reading token accounts… ${Math.round(i / pairs.length * 100)}%`;
      const res = await rpc("getMultipleAccounts", [chunk.map(c => c.key), { encoding: "jsonParsed" }]);
      res.value.forEach((acc, k) => {
        const amt = acc?.data?.parsed?.info?.tokenAmount?.uiAmount || 0;
        if (amt > 0) held[chunk[k].t.id] = (held[chunk[k].t.id] || 0) + amt;
      });
    }
    const rows = Object.entries(held).map(([id, amt]) => {
      const t = DATA.tokens.find(x => x.id === id);
      return { t, amt, val: amt * (t.price || 0) };
    }).sort((a, b) => b.val - a.val);
    if (!rows.length) { out.textContent = "No tracked DePIN tokens found in this wallet."; return; }
    const total = rows.reduce((s, r) => s + r.val, 0);
    out.innerHTML = `<p><b class="mono">${usd(total)}</b> in ${rows.length} DePIN token(s)</p><table>` +
      rows.map(r => `<tr><td>${r.t.symbol}</td><td class="r">${r.amt.toLocaleString("en-US")}</td>
        <td class="r">${usd(r.val)}</td><td class="r ${r.t.liq_to_mcap < 0.005 ? "flag" : ""}">${
        r.t.liq_to_mcap == null ? "–" : (r.t.liq_to_mcap * 100).toFixed(2) + "% coverage"}</td></tr>`).join("") +
      "</table>";
  } catch (e) {
    out.textContent = "Could not read this address (" + e.message + "). Public RPC may be rate limited; try again in a minute.";
  }
}document.getElementById("b-check").onclick = () => {
  const a = document.getElementById("i-addr").value.trim();
  if (/^[1-9A-HJ-NP-Za-km-z]{32,44}$/.test(a)) exposure(a);
  else document.getElementById("wallet-out").textContent = "That does not look like a Solana address.";
};
document.getElementById("b-connect").onclick = async () => {
  const p = window.phantom?.solana || window.solana;
  if (!p?.isPhantom) { document.getElementById("wallet-out").textContent = "Phantom not found. Paste an address instead."; return; }
  const { publicKey } = await p.connect();
  document.getElementById("i-addr").value = publicKey.toString();
  exposure(publicKey.toString());
};

load().catch(e => document.getElementById("stamp").textContent = "Data failed to load: " + e.message);
