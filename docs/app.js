// Solana DePIN Pulse – front end.
// Reads data/latest.json + data/history.json produced by scripts/fetch_data.py (CoinGecko API).
// No API key ever reaches the browser. Every string from data is escaped before it touches the DOM.
"use strict";

const TOKEN_PROGRAMS = ["TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PE6a4mNmY3X9hS"];
const ATA_PROGRAM = "ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL";
const RPCS = ["https://solana-rpc.publicnode.com", "https://api.mainnet-beta.solana.com"];
const IMG_HOSTS = ["coin-images.coingecko.com", "assets.coingecko.com"];
const ADDR_RE = /^[1-9A-HJ-NP-Za-km-z]{32,44}$/;
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = s => document.querySelector(s);
let DATA, HIST, sortKey = "market_cap", sortDir = -1;

// ---------- formatting & safety ----------
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = v => (typeof v === "number" && isFinite(v) ? v : null);
const usd = v => v == null ? "–" : v >= 1e9 ? "$" + (v / 1e9).toFixed(2) + "B" : v >= 1e6 ? "$" + (v / 1e6).toFixed(1) + "M"
  : v >= 1e3 ? "$" + (v / 1e3).toFixed(1) + "K" : "$" + v.toFixed(2);
const pct = (v, d = 1) => v == null ? "–" : (v > 0 ? "+" : "") + v.toFixed(d) + "%";
const imgOk = u => { try { const x = new URL(u); return x.protocol === "https:" && IMG_HOSTS.includes(x.hostname); } catch { return false; } };
const logo = (t, size = 20) => imgOk(t.image) ? `<img src="${esc(t.image)}" alt="" width="${size}" height="${size}" loading="lazy">` : "";

function clean(d) {
  // Accept only the fields we use, with the types we expect.
  if (!d || !Array.isArray(d.tokens)) throw new Error("bad data file");
  d.tokens = d.tokens.filter(t => t && typeof t.id === "string" && typeof t.mint === "string" && ADDR_RE.test(t.mint)).map(t => ({
    id: t.id, name: String(t.name || t.id), symbol: String(t.symbol || ""), image: t.image, mint: t.mint, native: !!t.native,
    sector: String(t.sector || "Other"), price: num(t.price), market_cap: num(t.market_cap) || 0, change_7d: num(t.change_7d),
    change_30d: num(t.change_30d), liquidity_usd: num(t.liquidity_usd), liq_to_mcap: num(t.liq_to_mcap), holders: num(t.holders),
    top10_pct: num(t.top10_pct), top_dex: t.top_dex ? String(t.top_dex) : null }));
  d.note = Array.isArray(d.note) ? d.note.map(String) : [];
  return d;
}

// ---------- boot ----------
async function load() {
  const [a, b] = await Promise.all([fetch("data/latest.json", { cache: "no-cache" }), fetch("data/history.json", { cache: "no-cache" })]);
  if (!a.ok || !b.ok) throw new Error("data not available");
  DATA = clean(await a.json()); HIST = await b.json();
  const t = new Date(DATA.generated_at);
  const stamp = isNaN(t) ? "–" : t.toISOString().slice(0, 16).replace("T", " ");
  $("#stamp").textContent = stamp; $("#hud-time").textContent = stamp.slice(5);
  $("#hud-share").textContent = (num(DATA.solana_share_pct) ?? 0).toFixed(1) + "% SOL";
  heroStats(); orbit(); note(); layers(); table(); sectors(); ribbon(); chart(); embedPicker();
  observe();
}

// ---------- hero ----------
function heroStats() {
  const nat = DATA.tokens.filter(t => t.native);
  const liq = nat.reduce((s, t) => s + (t.liquidity_usd || 0), 0);
  const vals = { share: num(DATA.solana_share_pct), native: num(DATA.solana_depin_market_cap), liq };
  document.querySelectorAll("[data-count]").forEach(el => { el.dataset.v = vals[el.dataset.count] ?? 0; el.textContent = "0"; });
  $("#share-note").textContent = `of ${usd(DATA.depin_total_market_cap)} across ${DATA.depin_coin_count} DePIN tokens`;
  $("#native-note").textContent = `${DATA.native_count} native tokens · +${usd(DATA.bridged_on_solana_market_cap)} bridged`;
  $("#liq-note").textContent = `${(liq / (vals.native || 1) * 100).toFixed(2)}% of native market cap`;
}
function countUp(el) {
  const v = +el.dataset.v, fmt = el.dataset.fmt, f = x => fmt === "pct" ? x.toFixed(1) + "%" : usd(x);
  if (REDUCED) { el.textContent = f(v); return; }
  const t0 = performance.now(), dur = 1400;
  const step = now => { const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 3); el.textContent = f(v * e); if (p < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
}

function orbit() {
  // seven largest native tokens as floating tiles; positions are fixed so the layout is stable
  const spots = [[34, 30, 1], [4, 4, 0], [66, 0, 0], [74, 56, 0], [6, 62, 0], [40, 80, 0], [84, 28, 0]];
  const ts = DATA.tokens.filter(t => t.native && imgOk(t.image)).slice(0, spots.length);
  $("#orbit").innerHTML = ts.map((t, i) => { const [x, y, big] = spots[i];
    return `<div class="tile${big ? " big" : ""}" data-x="${x}" data-y="${y}" data-d="${(i * 0.7).toFixed(1)}">${logo(t, big ? 60 : 36)}<span>${esc(t.symbol.toUpperCase())}</span></div>`; }).join("");
  document.querySelectorAll("#orbit .tile").forEach(el => { el.style.left = el.dataset.x + "%"; el.style.top = el.dataset.y + "%"; el.style.animationDelay = "-" + el.dataset.d + "s"; });
}

// ---------- weekly note ----------
function note() {
  // highlight figures after escaping, so the markup we add is the only markup on the page
  $("#note").innerHTML = DATA.note.map(l => `<li>${esc(l).replace(/([+-]?\d+(?:\.\d+)?%)/g, "<b>$1</b>")}</li>`).join("");
}

// ---------- exploded layers ----------
function layers() {
  const nat = DATA.tokens.filter(t => t.native);
  const liq = nat.reduce((s, t) => s + (t.liquidity_usd || 0), 0);
  const tops = nat.filter(t => t.market_cap >= 5e6 && t.top10_pct != null).map(t => t.top10_pct).sort((a, b) => a - b);
  const med = tops.length ? tops[Math.floor(tops.length / 2)] : null;
  $("#ly1").textContent = usd(DATA.depin_total_market_cap);
  $("#ly2").textContent = usd(DATA.solana_depin_market_cap);
  $("#ly2s").textContent = `${(num(DATA.solana_share_pct) ?? 0).toFixed(1)}% of layer 1`;
  $("#ly3").textContent = usd(liq);
  $("#ly3s").textContent = `${(liq / (DATA.solana_depin_market_cap || 1) * 100).toFixed(2)}% of layer 2`;
  $("#ly4").textContent = med == null ? "–" : med.toFixed(0) + "%";
}
function layerScroll() {
  const sec = $("#stack"), box = $("#layers");
  if (!sec || !box || innerWidth <= 980) { box && box.style.setProperty("--gap", "96px"); return; }
  const r = sec.getBoundingClientRect(), total = sec.offsetHeight - innerHeight;
  const p = Math.min(1, Math.max(0, -r.top / total));
  box.style.setProperty("--gap", (REDUCED ? 96 : 12 + p * 100).toFixed(1) + "px");
}

// ---------- table ----------
function table() {
  const withBridged = $("#cb-bridged").checked;
  const rows = DATA.tokens.filter(t => t.market_cap >= 250000 && (withBridged || t.native)).sort((x, y) => {
    const a = x[sortKey], b = y[sortKey];
    if (a == null) return 1; if (b == null) return -1;
    return (typeof a === "string" ? a.localeCompare(b) : a - b) * sortDir;
  });
  $("#row-count").textContent = `${rows.length} tokens · market cap ≥ $250K`;
  $("#tbl tbody").innerHTML = rows.map(t => {
    const cov = t.liq_to_mcap, thin = cov != null && cov < 0.005;
    const w = cov == null ? 0 : Math.min(100, cov / 0.05 * 100);
    return `<tr>
      <td>${logo(t)}${esc(t.name)}<span class="sym">${esc(t.symbol.toUpperCase())}${t.native ? "" : " · bridged"}</span></td>
      <td>${esc(t.sector)}</td>
      <td class="r">${usd(t.market_cap)}</td>
      <td class="r ${t.change_7d == null ? "" : t.change_7d >= 0 ? "up" : "down"}">${pct(t.change_7d)}</td>
      <td class="r">${usd(t.liquidity_usd)}</td>
      <td><span class="cov ${thin ? "flag" : ""}"><i><b data-w="${w.toFixed(1)}"></b></i>${cov == null ? "–" : (cov * 100).toFixed(2) + "%"}</span></td>
      <td class="r">${t.holders == null ? "–" : t.holders.toLocaleString("en-US")}</td>
      <td class="r ${t.top10_pct >= 50 ? (thin ? "risk" : "top-hi") : ""}">${t.top10_pct == null ? "–" : t.top10_pct.toFixed(1) + "%"}</td>
    </tr>`;
  }).join("");
  // widths via CSSOM (allowed by our CSP), not inline style attributes
  document.querySelectorAll("#tbl b[data-w]").forEach(b => { b.style.width = b.dataset.w + "%"; });
  document.querySelectorAll("#tbl th").forEach(th => {
    th.classList.toggle("sorted", th.dataset.k === sortKey);
    th.classList.toggle("asc", th.dataset.k === sortKey && sortDir === 1);
  });
}

// ---------- sectors rail + ribbon ----------
function sectors() {
  const nat = DATA.tokens.filter(t => t.native), total = DATA.solana_depin_market_cap || 1, by = {};
  nat.forEach(t => (by[t.sector] = by[t.sector] || []).push(t));
  const cards = Object.entries(by).map(([name, ts]) => {
    const mc = ts.reduce((s, t) => s + t.market_cap, 0);
    const w = ts.filter(t => t.change_7d != null && t.market_cap > 0);
    const ch = w.length ? w.reduce((s, t) => s + t.change_7d * t.market_cap, 0) / w.reduce((s, t) => s + t.market_cap, 0) : null;
    return { name, mc, ch, ts: ts.sort((a, b) => b.market_cap - a.market_cap) };
  }).sort((a, b) => (a.name === "Other") - (b.name === "Other") || b.mc - a.mc);
  $("#rail").innerHTML = cards.map(c => `<article class="card">
      <span class="meta">${c.ts.length} token${c.ts.length > 1 ? "s" : ""} · ${usd(c.mc)}</span>
      <div class="pct">${(c.mc / total * 100).toFixed(1)}%</div>
      <h3>${esc(c.name)}</h3>
      <span class="meta">7d, weighted: <span class="${c.ch == null ? "" : c.ch >= 0 ? "n-up" : "n-down"}">${pct(c.ch)}</span></span>
      <ul>${c.ts.slice(0, 4).map(t => `<li><span>${logo(t, 18)} ${esc(t.symbol.toUpperCase())}</span><span class="mono">${usd(t.market_cap)}</span></li>`).join("")}</ul>
    </article>`).join("");
  $("#ticks").innerHTML = cards.map((_, i) => `<i class="${i ? "" : "on"}"></i>`).join("");
  const rail = $("#rail");
  document.querySelectorAll(".pg").forEach(b => b.onclick = () => rail.scrollBy({ left: +b.dataset.dir * 364, behavior: REDUCED ? "auto" : "smooth" }));
  rail.addEventListener("scroll", () => {
    const i = Math.round(rail.scrollLeft / 364);
    document.querySelectorAll("#ticks i").forEach((t, k) => t.classList.toggle("on", k === i));
  }, { passive: true });
}
function ribbon() {
  const items = DATA.tokens.filter(t => t.native && t.market_cap >= 1e6).slice(0, 24).map(t =>
    `<span>${logo(t, 18)} ${esc(t.symbol.toUpperCase())} <em class="${t.change_7d >= 0 ? "n-up" : "n-down"}">${pct(t.change_7d)}</em></span>`).join("");
  $("#ribbon").innerHTML = items + items;  // doubled for a seamless loop
}

// ---------- chart ----------
function chart() {
  if (!window.Chart) return;
  Chart.defaults.font.family = "Inter, sans-serif"; Chart.defaults.color = "#5B6779"; Chart.defaults.borderColor = "#E2E8F0";
  const top = DATA.tokens.filter(t => t.native && Array.isArray(HIST.market_cap_30d?.[t.id]) && HIST.market_cap_30d[t.id][0]?.[1] > 0).slice(0, 6);
  const colors = ["#9945FF", "#14F195", "#64748B", "#94A3B8", "#CBD5E1", "#475569"];
  new Chart($("#c-mcap"), {
    type: "line",
    data: { datasets: top.map((t, i) => ({ label: t.symbol.toUpperCase(), data: HIST.market_cap_30d[t.id].map(([x, y]) => ({ x, y: +(y / HIST.market_cap_30d[t.id][0][1] * 100).toFixed(2) })),
      borderColor: colors[i], backgroundColor: colors[i], borderWidth: i < 2 ? 2.5 : 1.5, pointRadius: 0, tension: .25 })) },
    options: { responsive: true, maintainAspectRatio: false, animation: REDUCED ? false : { duration: 900 }, interaction: { mode: "index", intersect: false },
      scales: { x: { type: "linear", grid: { display: false }, ticks: { callback: v => new Date(v).toISOString().slice(5, 10), maxTicksLimit: 7 } },
                y: { ticks: { callback: v => v.toFixed(0) } } },
      plugins: { legend: { position: "bottom", labels: { boxWidth: 10, boxHeight: 10, usePointStyle: true } },
                 tooltip: { callbacks: { title: i => new Date(i[0].parsed.x).toISOString().slice(0, 10), label: c => ` ${c.dataset.label}: ${c.parsed.y.toFixed(1)} (${pct(c.parsed.y - 100)})` } } } }
  });
}

// ---------- embed ----------
function embedPicker() {
  const s = $("#s-embed");
  s.innerHTML = DATA.tokens.filter(t => Array.isArray(HIST.market_cap_30d?.[t.id]))
    .map(t => `<option value="${esc(t.id)}">${esc(t.name)} (${esc(t.symbol.toUpperCase())})</option>`).join("");
  const show = () => {
    const base = location.origin + location.pathname.replace(/[^/]*$/, "");
    $("#embed-code").textContent = `<iframe src="${base}embed.html?id=${encodeURIComponent(s.value)}" width="480" height="280" style="border:0" loading="lazy" title="DePIN chart"></iframe>`;
  };
  s.onchange = show; show();
}

// ---------- scroll: reveal, scrollspy, HUD ----------
function observe() {
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    e.target.classList.add("in");
    e.target.querySelectorAll?.("[data-count]").forEach(countUp);
    if (e.target.id === "note") e.target.querySelectorAll("li").forEach((li, i) => setTimeout(() => li.classList.add("in"), REDUCED ? 0 : i * 140));
    io.unobserve(e.target);
  }), { threshold: .15 });
  document.querySelectorAll(".reveal, #note").forEach(el => io.observe(el));

  const secs = [...document.querySelectorAll("[data-label]")];
  $("#hud-right").innerHTML = secs.map(s => `<a href="#${s.id}" data-id="${s.id}"><span>${esc(s.dataset.label)}</span><i></i></a>`).join("");
  const spy = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    const id = e.target.id;
    document.querySelectorAll("#hud-right a").forEach(a => a.classList.toggle("on", a.dataset.id === id));
    document.querySelectorAll("#tabs a").forEach(a => a.classList.toggle("on", a.getAttribute("href") === "#" + id));
  }), { rootMargin: "-45% 0px -50% 0px" });
  secs.forEach(s => spy.observe(s));
}
let ticking = false;
addEventListener("scroll", () => {
  if (ticking) return; ticking = true;
  requestAnimationFrame(() => {
    const h = document.documentElement, p = h.scrollTop / Math.max(1, h.scrollHeight - innerHeight);
    $("#hud-prog").style.height = (p * 100).toFixed(1) + "%";
    layerScroll(); ticking = false;
  });
}, { passive: true });
addEventListener("resize", layerScroll, { passive: true });

// ---------- table interactions ----------
document.querySelectorAll("#tbl th").forEach(th => th.addEventListener("click", () => {
  sortDir = th.dataset.k === sortKey ? -sortDir : (th.dataset.k === "name" || th.dataset.k === "sector" ? 1 : -1);
  sortKey = th.dataset.k; table();
}));
$("#cb-bridged").addEventListener("change", () => DATA && table());

// ---------- wallet exposure (read-only) ----------
// Free public RPCs block "list every token of a wallet", so we derive the wallet's associated token
// account for each tracked mint and read them 10 at a time with getMultipleAccounts.
async function rpc(method, params) {
  let last;
  for (const url of RPCS) {
    try {
      const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), 12000);
      const r = await fetch(url, { method: "POST", headers: { "content-type": "application/json" }, signal: ctl.signal,
        body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) });
      clearTimeout(to);
      const j = await r.json();
      if (j.error) throw new Error(j.error.message);
      return j.result;
    } catch (e) { last = e; }
  }
  throw last;
}
function ata(owner, mint, program) {
  const { PublicKey } = solanaWeb3;
  return PublicKey.findProgramAddressSync([new PublicKey(owner).toBuffer(), new PublicKey(program).toBuffer(), new PublicKey(mint).toBuffer()],
    new PublicKey(ATA_PROGRAM))[0].toBase58();
}
let busy = false;
async function exposure(addr) {
  const out = $("#wallet-out");
  if (busy) return; busy = true;
  try {
    if (!window.solanaWeb3) throw new Error("wallet library did not load");
    const pairs = [];
    for (const t of DATA.tokens) for (const p of TOKEN_PROGRAMS) pairs.push({ t, key: ata(addr, t.mint, p) });
    const held = {};
    for (let i = 0; i < pairs.length; i += 10) {
      out.textContent = `Reading token accounts… ${Math.round(i / pairs.length * 100)}%`;
      const chunk = pairs.slice(i, i + 10);
      const res = await rpc("getMultipleAccounts", [chunk.map(c => c.key), { encoding: "jsonParsed" }]);
      (res?.value || []).forEach((acc, k) => {
        const info = acc?.data?.parsed?.info;
        const amt = num(info?.tokenAmount?.uiAmount) || 0;
        if (amt > 0 && info.owner === addr) held[chunk[k].t.id] = (held[chunk[k].t.id] || 0) + amt;
      });
    }
    const rows = Object.entries(held).map(([id, amt]) => { const t = DATA.tokens.find(x => x.id === id); return { t, amt, val: amt * (t.price || 0) }; })
      .sort((a, b) => b.val - a.val);
    if (!rows.length) { out.textContent = "No tracked DePIN tokens found in this wallet."; return; }
    const total = rows.reduce((s, r) => s + r.val, 0);
    out.innerHTML = `<p><span class="total">${usd(total)}</span> in ${rows.length} DePIN token${rows.length > 1 ? "s" : ""}</p><table>` +
      rows.map(r => `<tr><td>${logo(r.t, 18)} ${esc(r.t.symbol.toUpperCase())}</td><td class="r">${r.amt.toLocaleString("en-US", { maximumFractionDigits: 2 })}</td>
        <td class="r">${usd(r.val)}</td><td class="r ${r.t.liq_to_mcap != null && r.t.liq_to_mcap < 0.005 ? "flag" : ""}">${
        r.t.liq_to_mcap == null ? "–" : (r.t.liq_to_mcap * 100).toFixed(2) + "% coverage"}</td></tr>`).join("") + "</table>";
  } catch (e) {
    out.textContent = "Could not read this address right now (" + (e.name === "AbortError" ? "timeout" : e.message) + "). Public RPC may be busy; try again in a minute.";
  } finally { busy = false; }
}
$("#b-check").onclick = () => {
  const a = $("#i-addr").value.trim();
  if (ADDR_RE.test(a)) exposure(a); else $("#wallet-out").textContent = "That does not look like a Solana address.";
};
$("#i-addr").addEventListener("keydown", e => { if (e.key === "Enter") $("#b-check").click(); });
$("#b-connect").onclick = async () => {
  const p = window.phantom?.solana || window.solana;
  if (!p?.isPhantom) { $("#wallet-out").textContent = "Phantom not found. Paste an address instead."; return; }
  try {
    const { publicKey } = await p.connect({ onlyIfTrusted: false });
    const a = publicKey.toString(); $("#i-addr").value = a; exposure(a);
  } catch { $("#wallet-out").textContent = "Connection was cancelled."; }
};

load().catch(e => { $("#stamp").textContent = "unavailable"; $("#note").innerHTML = `<li>Data failed to load: ${esc(e.message)}</li>`; });
