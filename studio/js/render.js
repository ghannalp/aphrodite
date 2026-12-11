// Bir pozu kareye çevirir: büyük tuvalde vektör çizim → piksele indirme → (isteğe bağlı) piksel katmanı.
//
// Model: {
//   rig,                                   // createRig(...)
//   draw(ctx, world, pose),                // büyük tuvale çizer; koordinatlar kare pikseli (0..112)
//   overlay?(img, world, pose),            // 112×112 çıktıya piksel piksel ayrıntı (göz, burun...)
//   pixelOpts?                             // pixelize seçenekleri
// }
import { worldTransforms } from "./rig.js";
import { pixelize } from "./pixelize.js";
import { PALETTE } from "./palette.js";

export const SCALE = 8;
export const W = 112;
export const H = 112;

let hiCanvas = null;
function hi() {
  if (!hiCanvas) {
    hiCanvas = typeof OffscreenCanvas !== "undefined" ? new OffscreenCanvas(W * SCALE, H * SCALE) : document.createElement("canvas");
    hiCanvas.width = W * SCALE;
    hiCanvas.height = H * SCALE;
  }
  return hiCanvas;
}

/** Vektör çizimi büyük tuvale yapar ve tuvali döndürür (önizleme için de kullanılır). */
export function drawHi(model, pose, canvas = hi()) {
  model = model.delegate?.(pose) || model;
  const ctx = canvas.getContext("2d", { willReadFrequently: true });
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
  const world = worldTransforms(model.rig, pose, { joints: true });
  const extra = model.draw(ctx, world, pose);
  return { canvas, world, extra };
}

/** Pozdan 112×112 piksel kare: {width, height, data}. */
export function renderFrame(model, pose) {
  // Model başka modelin pozunu tanırsa (önden animasyonda yandan oturuş kareleri) onu o modelle çiz
  const dm = model.delegate?.(pose);
  if (dm) return renderFrame(dm, pose);
  // pose.clip = [c, dir]: kapaklı kum kabının kapı düzlemi. dir +1 → x ≥ c sütunları silinir (kedi kapıdan içeri
  // girdi), dir −1 → x ≤ c silinir (içeriden çıkıyor). Kapağın arkası kedinin karesine işlenir (eki-4).
  if (pose.clip) {
    const { clip: [c, dir], ...rest } = pose;
    const out = renderFrame(model, rest);
    for (let y = 0; y < out.height; y++)
      for (let x = 0; x < out.width; x++)
        if (dir > 0 ? x >= c : x <= c) out.data.fill(0, (y * out.width + x) * 4, (y * out.width + x) * 4 + 4);
    return out;
  }
  // pose.pixMirror = c: kare piksel düzeyinde aynalanır (sütun i ← c − i). Uygulamanın sola bakış aynasıyla
  // (zemin noktası çevresinde) birebir aynı sonuç verir; dönüşün ikinci yarısı bununla çizilir ki dikiş tutsun.
  if (pose.pixMirror != null) {
    const { pixMirror: c, ...rest } = pose;
    const src = renderFrame(model, rest);
    const out = { width: src.width, height: src.height, data: new Uint8ClampedArray(src.data.length) };
    for (let y = 0; y < src.height; y++)
      for (let x = 0; x < src.width; x++) {
        const j = c - x;
        if (j < 0 || j >= src.width) continue;
        const a = (y * src.width + x) * 4, b = (y * src.width + j) * 4;
        for (let k = 0; k < 4; k++) out.data[a + k] = src.data[b + k];
      }
    return out;
  }
  // Aynalı (simetrik) modelde tek yanlı hareket (ör. önden yoğurmada tek pati kalkar): model iki simetrik poz verir;
  // sol yarı (sütun ≤ axis) birinden, sağ yarı ötekinden alınır. Kafa/yüz iki pozda aynı → dikiş görünmez.
  const sp = model.splitPose?.(pose);
  if (sp) {
    const L = renderFrame(model, sp.left), R = renderFrame(model, sp.right);
    for (let y = 0; y < L.height; y++)
      for (let x = sp.axis + 1; x < L.width; x++) {
        const i = (y * L.width + x) * 4;
        for (let c = 0; c < 4; c++) L.data[i + c] = R.data[i + c];
      }
    return L;
  }
  const { canvas, world, extra } = drawHi(model, pose);
  const img = pixelize(canvas, PALETTE, { w: W, h: H, outline: true, dither: false, ...(model.pixelOpts || {}) });
  if (model.overlay) model.overlay(img, world, pose, extra);
  return img;
}

/** Piksel yardımcıları (overlay için). */
export function putPx(img, x, y, rgb) {
  x = Math.round(x); y = Math.round(y);
  if (x < 0 || y < 0 || x >= img.width || y >= img.height) return;
  const i = (y * img.width + x) * 4;
  img.data[i] = rgb[0]; img.data[i + 1] = rgb[1]; img.data[i + 2] = rgb[2]; img.data[i + 3] = 255;
}
export function getPx(img, x, y) {
  const i = (Math.round(y) * img.width + Math.round(x)) * 4;
  return [img.data[i], img.data[i + 1], img.data[i + 2], img.data[i + 3]];
}

/**
 * Animasyon tanımından kare listesi.
 * def: {name, loop, view?, frames: [{pose, ms, dx?, ax?, ay?}]}  (anims tarafı üretir)
 */
export function renderAnimation(model, def) {
  return def.frames.map((f) => renderFrame(model, f.pose));
}
