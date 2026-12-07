// Stüdyo sayfası: model/animasyon seçimi, oynatma, büyük + 1:1 + sahte masaüstü görünümleri, dışa aktarım.
import { renderFrame, drawHi, W, H, SCALE } from "./render.js";
import { buildSheet } from "./export.js";
import { metaOf } from "./anim.js";
import * as demo from "./demo_tail.js";

const $ = (id) => document.getElementById(id);
const status = (t) => ($("status").textContent = t);

const MODELS = { demo: { label: "Deneme: kuyruk", ...demo } };
try {
  const cat = await import("./cat/model_side.js");
  MODELS.afrodit = { label: "Afrodit (yandan)", ...cat };
} catch (e) {
  console.warn("Afrodit modeli yüklenemedi:", e);
}

const params = new URLSearchParams(location.hash.slice(1));
const state = {
  model: params.get("model") && MODELS[params.get("model")] ? params.get("model") : (MODELS.afrodit ? "afrodit" : "demo"),
  anim: params.get("anim"),
  mode: params.get("mode") || "anim",
  frame: 0,
  playing: params.get("play") !== "0",
  speed: 1,
  frames: [], // [{img, f}]
  def: null,
  deskX: 400,
  facing: 1,
};

const desktop = new Image();
desktop.src = "local/desktop.jpg";
desktop.onerror = () => status("local/desktop.jpg yok — sahte masaüstü düz renk");

function saveHash() {
  const p = new URLSearchParams({ model: state.model, mode: state.mode });
  if (state.anim) p.set("anim", state.anim);
  history.replaceState(null, "", "#" + p);
}

function toImageData(img) {
  return new ImageData(new Uint8ClampedArray(img.data), img.width, img.height);
}

// ---------- model / animasyon seçimi ----------
function fillModels() {
  $("model").innerHTML = Object.entries(MODELS).map(([k, m]) => `<option value="${k}">${m.label}</option>`).join("");
  $("model").value = state.model;
}
function fillAnims() {
  const names = Object.keys(MODELS[state.model].anims);
  if (!names.includes(state.anim)) state.anim = names[0];
  $("anim").innerHTML = names.map((n) => `<option>${n}</option>`).join("");
  $("anim").value = state.anim;
}

function loadAnim() {
  const M = MODELS[state.model];
  const t0 = performance.now();
  const def = M.anims[state.anim]();
  state.def = def;
  state.frames = def.frames.map((f) => ({ f, img: renderFrame(M.model, f.pose), id: null }));
  for (const fr of state.frames) fr.id = toImageData(fr.img);
  state.frame = 0;
  state.acc = 0;
  const total = def.frames.reduce((s, f) => s + f.ms, 0);
  status(`${def.name}: ${def.frames.length} kare, ${(total / 1000).toFixed(2)} sn${def.loop ? " (döngü)" : ""} · ${Math.round(performance.now() - t0)} ms'de üretildi`);
  saveHash();
  paint();
}

// ---------- çizim ----------
const off1 = document.createElement("canvas");
off1.width = W; off1.height = H;

function paintFrameTo(canvas, fr, scale, mirror) {
  const ctx = canvas.getContext("2d");
  ctx.imageSmoothingEnabled = false;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  off1.getContext("2d").putImageData(fr.id, 0, 0);
  ctx.save();
  if (mirror) { ctx.translate(canvas.width, 0); ctx.scale(-1, 1); }
  ctx.drawImage(off1, 0, 0, W * scale, H * scale);
  ctx.restore();
}

function paint() {
  const fr = state.frames[state.frame];
  if (!fr) return;
  const mirror = $("mirror").checked;
  paintFrameTo($("big"), fr, 8, mirror);
  const big = $("big").getContext("2d");
  if ($("grid").checked) {
    big.strokeStyle = "rgba(0,0,0,0.12)";
    big.lineWidth = 1;
    big.beginPath();
    for (let i = 0; i <= W; i++) { big.moveTo(i * 8 + 0.5, 0); big.lineTo(i * 8 + 0.5, H * 8); big.moveTo(0, i * 8 + 0.5); big.lineTo(W * 8, i * 8 + 0.5); }
    big.stroke();
  }
  if ($("ground").checked) {
    const ax = mirror ? W - 1 - fr.f.ax : fr.f.ax;
    big.fillStyle = "rgba(255,40,80,0.8)";
    big.fillRect(ax * 8, fr.f.ay * 8, 8, 8);
    big.fillRect(0, fr.f.ay * 8 + 3, W * 8, 2);
  }
  paintFrameTo($("one-a"), fr, 1, mirror);
  paintFrameTo($("one-b"), fr, 1, mirror);
  // pürüzsüz önizleme
  const { canvas } = drawHi(MODELS[state.model].model, fr.f.pose);
  const s = $("smooth").getContext("2d");
  s.clearRect(0, 0, 224, 224);
  s.save();
  if (mirror) { s.translate(224, 0); s.scale(-1, 1); }
  s.drawImage(canvas, 0, 0, 224, 224);
  s.restore();
  $("frameinfo").textContent = `kare ${state.frame + 1}/${state.frames.length} · ${fr.f.ms} ms · dx ${fr.f.dx}`;
  paintDesk();
}

function paintDesk() {
  const c = $("desk"), ctx = c.getContext("2d");
  ctx.imageSmoothingEnabled = false;
  if (desktop.complete && desktop.naturalWidth) ctx.drawImage(desktop, 0, desktop.naturalHeight - c.height, c.width, c.height, 0, 0, c.width, c.height);
  else { ctx.fillStyle = "#2b5f8a"; ctx.fillRect(0, 0, c.width, c.height); }
  const fr = state.frames[state.frame];
  if (!fr) return;
  off1.getContext("2d").putImageData(fr.id, 0, 0);
  const mirror = state.facing < 0 !== $("mirror").checked;
  const ax = mirror ? W - 1 - fr.f.ax : fr.f.ax;
  const x = Math.round(state.deskX - ax), y = c.height - 1 - fr.f.ay;
  ctx.save();
  if (mirror) { ctx.translate(x + W, y); ctx.scale(-1, 1); ctx.drawImage(off1, 0, 0); }
  else ctx.drawImage(off1, x, y);
  ctx.restore();
}

// ---------- oynatma ----------
let last = performance.now();
function tick(now) {
  const dt = (now - last) * state.speed;
  last = now;
  if (state.playing && state.frames.length && state.mode === "anim") {
    state.acc += dt;
    let changed = false;
    let guard = 0;
    while (state.acc >= state.frames[state.frame].f.ms && guard++ < 50) {
      state.acc -= state.frames[state.frame].f.ms;
      advance(1);
      changed = true;
    }
    if (changed) paint();
  }
  requestAnimationFrame(tick);
}

function advance(step) {
  const n = state.frames.length;
  const fr = state.frames[state.frame];
  if (step > 0) {
    const dir = state.facing * ($("mirror").checked ? -1 : 1);
    state.deskX += fr.f.dx * dir;
    if (state.deskX > 1880) state.deskX = 60;
    if (state.deskX < 40) state.deskX = 1860;
  }
  if (!state.def.loop && step > 0 && state.frame === n - 1) {
    // tek seferlik: sonda biraz bekle, sonra başa
    state.acc -= 900;
    state.frame = 0;
    return;
  }
  state.frame = (state.frame + step + n) % n;
}

// ---------- pozlar galerisi ----------
function renderPoses() {
  const M = MODELS[state.model];
  const host = $("poses");
  host.innerHTML = "";
  for (const [name, pose] of Object.entries(M.poses || {})) {
    const img = renderFrame(M.model, pose);
    const id = toImageData(img);
    const card = document.createElement("div");
    card.className = "card pose-card";
    card.innerHTML = `<h3>${name}</h3>`;
    const big = document.createElement("canvas");
    big.width = W * 4; big.height = H * 4; big.className = "px checker big4";
    const row = document.createElement("div");
    row.className = "row"; row.style.marginTop = "8px";
    const mk = (cls) => { const d = document.createElement("div"); d.className = "one " + cls; const c = document.createElement("canvas"); c.width = W; c.height = H; c.className = "px"; d.append(c); row.append(d); return c; };
    const a = mk("light"), b = mk("dark");
    const sm = document.createElement("canvas");
    sm.width = 224; sm.height = 224; sm.className = "checker";
    row.append(sm);
    card.append(big, row);
    host.append(card);
    const fr = { id, f: { ax: 0, ay: 0 } };
    paintFrameTo(big, fr, 4, false);
    paintFrameTo(a, fr, 1, false);
    paintFrameTo(b, fr, 1, false);
    sm.getContext("2d").drawImage(drawHi(M.model, pose).canvas, 0, 0, 224, 224);
  }
}

function setMode(m) {
  state.mode = m;
  $("mode-anim").classList.toggle("on", m === "anim");
  $("mode-poses").classList.toggle("on", m === "poses");
  $("view-anim").hidden = m !== "anim";
  $("view-poses").hidden = m !== "poses";
  $("anim-tools").style.display = m === "anim" ? "" : "none";
  saveHash();
  if (m === "poses") renderPoses();
}

// ---------- dışa aktarım ----------
async function blobToB64(blob) {
  const buf = new Uint8Array(await blob.arrayBuffer());
  let s = "";
  for (let i = 0; i < buf.length; i += 0x8000) s += String.fromCharCode(...buf.subarray(i, i + 0x8000));
  return btoa(s);
}

async function exportAnim(name) {
  const M = MODELS[state.model];
  const def = M.anims[name]();
  const frames = def.frames.map((f) => renderFrame(M.model, f.pose));
  const { png, json } = await buildSheet(frames, metaOf(def));
  const res = await fetch(`/export/${name}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ png: await blobToB64(png), json }),
  });
  if (!res.ok) throw new Error(`${name}: ${res.status} ${await res.text()}`);
  return json;
}

$("export-one").onclick = async () => {
  try { status("dışa aktarılıyor…"); await exportAnim(state.anim); status(`✔ ${state.anim} app/assets/'e yazıldı`); }
  catch (e) { status("✖ " + e.message); console.error(e); }
};
$("export-all").onclick = async () => {
  const names = Object.keys(MODELS[state.model].anims);
  try {
    for (const [i, n] of names.entries()) { status(`dışa aktarılıyor ${i + 1}/${names.length}: ${n}`); await exportAnim(n); }
    status(`✔ ${names.length} animasyon app/assets/'e yazıldı`);
  } catch (e) { status("✖ " + e.message); console.error(e); }
};
// Otomasyon için (konsoldan): window.studio.exportAll()
window.studio = { exportAnim, state, MODELS, exportAll: () => $("export-all").onclick() };

// ---------- olaylar ----------
$("model").onchange = () => { state.model = $("model").value; fillAnims(); state.mode === "poses" ? renderPoses() : loadAnim(); };
$("anim").onchange = () => { state.anim = $("anim").value; loadAnim(); };
$("play").onclick = () => { state.playing = !state.playing; $("play").textContent = state.playing ? "⏸" : "▶︎"; };
$("prev").onclick = () => { state.playing = false; $("play").textContent = "▶︎"; advance(-1); paint(); };
$("next").onclick = () => { state.playing = false; $("play").textContent = "▶︎"; advance(1); paint(); };
$("first").onclick = () => { state.frame = 0; state.acc = 0; paint(); };
$("speed").onchange = () => (state.speed = +$("speed").value);
for (const id of ["grid", "ground", "mirror"]) $(id).onchange = paint;
$("mode-anim").onclick = () => setMode("anim");
$("mode-poses").onclick = () => setMode("poses");
document.addEventListener("keydown", (e) => {
  if (e.target.tagName === "SELECT") return;
  if (e.key === " ") { e.preventDefault(); $("play").click(); }
  if (e.key === "ArrowLeft") $("prev").click();
  if (e.key === "ArrowRight") $("next").click();
});
desktop.onload = paintDesk;

fillModels();
fillAnims();
if (!state.playing) $("play").textContent = "▶︎";
loadAnim();
setMode(state.mode);
requestAnimationFrame(tick);
