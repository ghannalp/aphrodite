// Stüdyo sayfası: model/animasyon seçimi, oynatma, büyük + 1:1 + sahte masaüstü görünümleri, dışa aktarım.
import { renderFrame, drawHi, W, H, SCALE } from "./render.js";
import { buildSheet } from "./export.js";
import { metaOf, mergeDuplicateFrames } from "./anim.js";
import { worldTransforms } from "./rig.js";
import { apply } from "./geom.js";
import * as demo from "./demo_tail.js";

const $ = (id) => document.getElementById(id);
const status = (t) => ($("status").textContent = t);

const MODELS = { demo: { label: "Deneme: kuyruk", ...demo } };
try {
  const cat = await import("./cat/model_side.js");
  MODELS.afrodit = { label: "Afrodit (yandan)", ...cat };
  const front = await import("./cat/model_front.js");
  const frontAnims = await import("./cat/anims_front.js");
  MODELS.afrodit_front = { label: "Afrodit (önden)", ...front, poses: { "loaf-onden": front.loafFront, "uyku-onden": front.sleepFront, "kose-oturus": front.sitCorner, "oturus-onden": front.sitFrontTuck }, anims: frontAnims.anims };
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
  const merged = mergeDuplicateFrames(def.frames, def.frames.map((f) => renderFrame(M.model, f.pose)));
  state.frames = merged.frames.map((f, i) => ({ f, img: merged.imgs[i], id: null }));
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
  const merged = mergeDuplicateFrames(def.frames, def.frames.map((f) => renderFrame(M.model, f.pose)));
  const { png, json } = await buildSheet(merged.imgs, metaOf({ ...def, frames: merged.frames }));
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
// İnceleme: pozları/kareleri büyütülmüş tek PNG olarak studio/local/snaps/'e yazar.
async function snap(name, items, zoom = 4, cols = 4) {
  const M = MODELS[state.model];
  const rows = Math.ceil(items.length / cols);
  const c = document.createElement("canvas");
  c.width = cols * W * zoom; c.height = rows * H * zoom;
  const ctx = c.getContext("2d");
  ctx.imageSmoothingEnabled = false;
  ctx.fillStyle = "#c9c9d0"; ctx.fillRect(0, 0, c.width, c.height);
  items.forEach((pose, i) => {
    const id = toImageData(renderFrame(M.model, pose));
    off1.getContext("2d").putImageData(id, 0, 0);
    ctx.drawImage(off1, (i % cols) * W * zoom, Math.floor(i / cols) * H * zoom, W * zoom, H * zoom);
  });
  const blob = await new Promise((r) => c.toBlob(r, "image/png"));
  await fetch(`/snap/${name}`, { method: "POST", body: JSON.stringify({ png: await blobToB64(blob) }) });
  return `${c.width}x${c.height}`;
}
async function snapSmooth(name, items, size = 448, cols = 4) {
  const M = MODELS[state.model];
  const c = document.createElement("canvas");
  c.width = cols * size; c.height = Math.ceil(items.length / cols) * size;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#c9c9d0"; ctx.fillRect(0, 0, c.width, c.height);
  items.forEach((pose, i) => ctx.drawImage(drawHi(M.model, pose).canvas, (i % cols) * size, Math.floor(i / cols) * size, size, size));
  const blob = await new Promise((r) => c.toBlob(r, "image/png"));
  await fetch(`/snap/${name}`, { method: "POST", body: JSON.stringify({ png: await blobToB64(blob) }) });
}
// Kullanıcıya gösterilecek inceleme görseli: üstte pozlar büyük (zoom×), altta sahte masaüstünde 1:1.
async function snapReview(name, poses, zoom = 3, labels = null) {
  const M = MODELS[state.model];
  const n = poses.length, cw = W * zoom;
  const c = document.createElement("canvas");
  const deskH = 170;
  c.width = Math.max(n * cw, 900); c.height = H * zoom + 28 + deskH;
  const ctx = c.getContext("2d");
  ctx.imageSmoothingEnabled = false;
  ctx.fillStyle = "#e4e2dc"; ctx.fillRect(0, 0, c.width, H * zoom + 28);
  ctx.font = "16px system-ui"; ctx.fillStyle = "#333";
  const ids = poses.map((p) => toImageData(renderFrame(M.model, p)));
  ids.forEach((id, i) => {
    off1.getContext("2d").putImageData(id, 0, 0);
    ctx.drawImage(off1, i * cw, 24, cw, H * zoom);
    if (labels) ctx.fillText(labels[i], i * cw + 8, 18);
  });
  const y0 = H * zoom + 28;
  if (desktop.complete && desktop.naturalWidth) ctx.drawImage(desktop, 300, desktop.naturalHeight - deskH, c.width, deskH, 0, y0, c.width, deskH);
  ids.forEach((id, i) => {
    off1.getContext("2d").putImageData(id, 0, 0);
    ctx.drawImage(off1, 120 + i * 150, c.height - 1 - 109);
  });
  const blob = await new Promise((r) => c.toBlob(r, "image/png"));
  await fetch(`/snap/${name}`, { method: "POST", body: JSON.stringify({ png: await blobToB64(blob) }) });
}
// Önizleme (yönetici → kullanıcı): solda 8× büyük, ortada 1:1 (açık ve koyu zemin), sağda sahte masaüstünde 1:1.
async function snapPreview(name, pose, title) {
  const M = MODELS[state.model];
  const id = toImageData(renderFrame(M.model, pose));
  off1.getContext("2d").putImageData(id, 0, 0);
  const c = document.createElement("canvas");
  const deskW = 360, deskH = 220;
  c.width = 896 + 24 + 140 + 24 + deskW + 16; c.height = 896 + 40;
  const ctx = c.getContext("2d");
  ctx.imageSmoothingEnabled = false;
  ctx.fillStyle = "#e4e2dc"; ctx.fillRect(0, 0, c.width, c.height);
  ctx.fillStyle = "#222"; ctx.font = "20px system-ui";
  ctx.fillText(title, 10, 26);
  ctx.font = "14px system-ui";
  ctx.drawImage(off1, 0, 40, 896, 896);
  const x1 = 896 + 24;
  ctx.fillText("8× büyük  |  1:1 gerçek boyut", x1, 26);
  ctx.fillStyle = "#f3f1ec"; ctx.fillRect(x1, 60, 140, 140);
  ctx.drawImage(off1, x1 + 14, 74);
  ctx.fillStyle = "#33343d"; ctx.fillRect(x1, 220, 140, 140);
  ctx.drawImage(off1, x1 + 14, 234);
  const x2 = x1 + 140 + 24;
  ctx.fillStyle = "#222"; ctx.fillText("masaüstünde 1:1", x2, 54);
  if (desktop.complete && desktop.naturalWidth) ctx.drawImage(desktop, 1000, desktop.naturalHeight - deskH, deskW, deskH, x2, 60, deskW, deskH);
  ctx.drawImage(off1, x2 + 120, 60 + deskH - 1 - 109);
  const blob = await new Promise((r) => c.toBlob(r, "image/png"));
  await fetch(`/onizleme/${name}`, { method: "POST", body: JSON.stringify({ png: await blobToB64(blob) }) });
}
// Yüz yakın planı: her durum için kafa çevresi (40×40 piksel) zoom× büyütülmüş, yan yana.
async function snapFace(name, items, zoom = 14) {
  const M = MODELS[state.model];
  const R = 40, cw = R * zoom;
  const c = document.createElement("canvas");
  c.width = items.length * (cw + 16); c.height = cw + 40;
  const ctx = c.getContext("2d");
  ctx.imageSmoothingEnabled = false;
  ctx.fillStyle = "#e4e2dc"; ctx.fillRect(0, 0, c.width, c.height);
  ctx.fillStyle = "#222"; ctx.font = "22px system-ui";
  items.forEach(([label, pose], i) => {
    const id = toImageData(renderFrame(M.model, pose));
    off1.getContext("2d").putImageData(id, 0, 0);
    const h = apply(worldTransforms(M.model.rig, pose).get("head"), [0, 0]);
    const fwd = (pose.face?.view ?? 0) < 0.5 ? 5 : 0; // profilde burun ve bıyıklar kesilmesin
    const sx = Math.round(h[0] - R / 2 + fwd), sy = Math.round(h[1] - R / 2);
    ctx.drawImage(off1, sx, sy, R, R, i * (cw + 16), 40, cw, cw);
    ctx.fillText(label, i * (cw + 16) + 8, 28);
    // köşede gerçek boyut (1:1), açık zemin üstünde
    ctx.fillStyle = "#f3f1ec"; ctx.fillRect(i * (cw + 16) + cw - 56, 44, 52, 52);
    ctx.drawImage(off1, sx, sy, R, R, i * (cw + 16) + cw - 50, 50, R, R);
    ctx.fillStyle = "#222";
  });
  const blob = await new Promise((r) => c.toBlob(r, "image/png"));
  await fetch(`/onizleme/${name}`, { method: "POST", body: JSON.stringify({ png: await blobToB64(blob) }) });
}
async function previewFace() {
  const M = MODELS[state.model];
  const r = M.review || {};
  await snapFace("yuz-yakin", [["açık", r["yuz-acik"]], ["yarım", r["yuz-yarim"]], ["kapalı", r["yuz-kapali"]], ["esneme", r["yuz-esneme"]], ["dil", r["yuz-dil"]]]);
}
// Animasyon önizlemesi için: kareleri (birleştirilmiş) 1:1 şerit PNG + süreler JSON olarak studio/local/snaps/'e.
async function snapAnim(name) {
  const M = MODELS[state.model];
  const def = M.anims[name]();
  const merged = mergeDuplicateFrames(def.frames, def.frames.map((f) => renderFrame(M.model, f.pose)));
  const c = document.createElement("canvas");
  c.width = W * merged.imgs.length; c.height = H;
  merged.imgs.forEach((im, i) => c.getContext("2d").putImageData(toImageData(im), i * W, 0));
  const blob = await new Promise((r) => c.toBlob(r, "image/png"));
  const json = { name, loop: def.loop, frames: merged.frames.map(({ ms, dx, ax, ay }) => ({ ms, dx, ax, ay })) };
  await fetch(`/snap/anim-${name}`, { method: "POST", body: JSON.stringify({ png: await blobToB64(blob), json }) });
  return { frames: merged.frames.length, ms: merged.frames.reduce((s, f) => s + f.ms, 0) };
}
// Tepsi simgesi için yalnız kafa: 1:1 çizilir, kafa merkezi çevresinden 32×32 kırpılır (studio/local/snaps/icon-head.png).
async function snapIcon() {
  const M = MODELS[state.model];
  const pose = M.poses["oturma"];
  const img = toImageData(renderFrame(M.headModel, pose));
  off1.getContext("2d").putImageData(img, 0, 0);
  const h = apply(worldTransforms(M.model.rig, pose).get("head"), [0, 0]);
  const c = document.createElement("canvas");
  c.width = 32; c.height = 32;
  c.getContext("2d").drawImage(off1, Math.round(h[0]) - 16, Math.round(h[1]) - 16, 32, 32, 0, 0, 32, 32);
  const blob = await new Promise((r) => c.toBlob(r, "image/png"));
  await fetch(`/snap/icon-head`, { method: "POST", body: JSON.stringify({ png: await blobToB64(blob) }) });
  return "ok";
}
async function previewAll() {
  const M = MODELS[state.model];
  const all = { ...M.poses, ...(M.review || {}) };
  for (const [k, p] of Object.entries(all)) await snapPreview(k.replace(/[^a-z0-9_-]/g, ""), p, k);
  return Object.keys(all);
}
// Otomasyon için (konsoldan): window.studio.exportAll()
window.studio = { snapFace, snapIcon, snapAnim, previewFace, previewAll, snapPreview, snap, snapSmooth, snapReview, renderFrame, exportAnim, state, MODELS, exportAll: () => $("export-all").onclick() };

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
