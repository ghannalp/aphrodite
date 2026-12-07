// Afrodit ÖNDEN model (eki-2): izleyiciye dönük yatış (loaf_front), önden uyku, yoğurma, köşe oturuşu.
// Kafa = onaylı izleyiciye dönük kafa (head.js/ears.js/face.js, face.view 1). Gövde önden yeni çizim:
// arkada kalça tümsekleri, önde geniş göğüs (açık önlük), göğüsten inen iki ön bacak, parmaklı patiler, yanda kuyruk.
// Oranlar poz-a.jpeg'den: kafa (kulak→çene) toplam yüksekliğin ~%42'si, omuzlar kafa genişliğinin ~1,1 katı,
// her pati kafa genişliğinin ~%40'ı.
import { createRig } from "../rig.js";
import { C } from "../palette.js";
import { pathSmooth, tubeOutline, fluffOutline, polyPath, linGrad, radGrad } from "../draw.js";
import { newLayers, applyLayers, addFill, addLine } from "../lines.js";
import { GROUND } from "./rig_side.js";
import * as head from "./parts/head.js";
import * as ears from "./parts/ears.js";
import * as face from "./parts/face.js";

export const rig = createRig([
  { name: "root", parent: null, x: 0, y: 0, len: 0, angle: 0 },
  { name: "head", parent: "root", x: 0, y: -44, len: 0, angle: 0, absRot: true },
]);

const G = GROUND - 0.5;

/** Ön pati (önden): yuvarlak, altta üç parmak tümseği, aralarında parmak çizgileri. (cx, alt kenar gy) */
// Patiler öne uzandığı için önden iri görünür (poz-a: her pati toplam yüksekliğin ~%24'ü, göğüs genişliğinin ~%35'i).
function frontPaw(ctx, L, cx, gy, w, lift, far, h = 10) {
  const y = gy - lift;
  const pts = [[cx - w / 2, y], [cx - w / 2 - 0.5, y - h * 0.55], [cx - w / 3, y - h], [cx + w / 3, y - h], [cx + w / 2 + 0.5, y - h * 0.55], [cx + w / 2, y],
    [cx + w / 3, y + 0.6], [cx, y + 0.3], [cx - w / 3, y + 0.6]];
  ctx.beginPath();
  pathSmooth(ctx, pts, true, 0.9);
  ctx.fillStyle = linGrad(ctx, cx, y - h, cx, y, [[0, far ? C.mist2 : C.mist1], [0.5, far ? C.blue1 : C.mist2], [1, far ? C.blue2 : C.blue1]]);
  ctx.fill();
  if (L) {
    addFill(L, pts);
    // pati üst kenarı: bacaktan ayrılsın (yuvarlak pati okunur)
    addLine(L, [[cx - w / 2 + 0.6, y - h * 0.55], [cx - w / 3, y - h + 0.6], [cx + w / 3, y - h + 0.6], [cx + w / 2 - 0.6, y - h * 0.55]], 1);
    // üç parmak: aralarında iki kısa çizgi, pati ucunda
    addLine(L, [[cx - w / 6, y - h * 0.42], [cx - w / 6, y + 0.2]], 2);
    addLine(L, [[cx + w / 6, y - h * 0.42], [cx + w / 6, y + 0.2]], 2);
  }
}

function draw(ctx, w, pose) {
  const S = { world: w.draw, joint: w.joint, pose, layers: newLayers() };
  const cx = pose.x, gy = pose.y;
  const b = (pose.breath || 0) * (pose.breathAmp ?? 1);
  const F = pose.front || {};
  ctx.save();
  ctx.beginPath(); ctx.rect(0, 0, 112, GROUND); ctx.clip();

  // 1) arkada kalça tümsekleri (gölgede)
  for (const sx of [-1, 1]) {
    ctx.beginPath();
    ctx.ellipse(cx + sx * 13.5, gy - 6, 8, 7, 0, 0, Math.PI * 2);
    ctx.fillStyle = linGrad(ctx, cx, gy - 14, cx, gy, [[0, C.cream2], [1, C.cream3]]);
    ctx.fill();
  }
  // 2) kuyruk: sağ yanda yere dolanmış, ucu öne (koyulaşır)
  if (F.tail !== false) {
    const tc = [[cx + 16, gy - 9], [cx + 20.5, gy - 6], [cx + 22, gy - 2.8], [cx + 18.5, gy - 1.8], [cx + 14.5, gy - 2.2]];
    const out = tubeOutline(tc, [3.6, 3.6, 3.4, 3.1, 2.8], 6);
    ctx.beginPath(); pathSmooth(ctx, out, true, 0.8);
    ctx.fillStyle = linGrad(ctx, cx + 18, gy - 9, cx + 16, gy - 2, [[0, C.mist2], [0.5, C.blue1], [1, C.blue3]]);
    ctx.fill();
  }
  // 3) gövde: geniş, yuvarlak omuzlar; göğüs önlüğü açık. Nefeste genişler, tepe kalkar.
  const sw = 1 + 0.035 * b;
  // omuzlar kafa genişliğinin ~1,1 katı (poz-a)
  const body = [[-15, 0], [-16.5, -10], [-15, -21], [-10, -28 - b], [0, -31 - b], [10, -28 - b], [15, -21], [16.5, -10], [15, 0]]
    .map(([x, y]) => [cx + x * sw * (F.width ?? 1), gy + y]);
  const bodyFl = fluffOutline(body, [{ from: 0.1, to: 0.4, amp: 0.7, n: 3 }, { from: 0.6, to: 0.9, amp: 0.7, n: 3 }], { steps: 8, seed: 31 });
  ctx.beginPath(); polyPath(ctx, bodyFl);
  ctx.fillStyle = linGrad(ctx, cx - 16, 0, cx + 16, 0, [[0, C.cream3], [0.22, C.cream2], [0.5, C.cream1], [0.78, C.cream2], [1, C.cream3]]);
  ctx.fill();
  ctx.save(); ctx.clip();
  ctx.fillStyle = radGrad(ctx, cx, gy - 21, 0, 11, [[0, C.cream0], [0.6, "rgba(247,243,238,0.7)"], [1, "rgba(247,243,238,0)"]]);
  ctx.fillRect(cx - 14, gy - 34, 28, 28);
  ctx.restore();
  addFill(S.layers, bodyFl);

  // 4) ön bacaklar: göğüsten patilere (önden kısalmış sütunlar), dış yanları gölgede
  const paws = F.paws || [{ x: -7.2, lift: 0 }, { x: 7.2, lift: 0 }];
  paws.forEach((p, i) => {
    const sx = i === 0 ? -1 : 1;
    const top = [cx + sx * 6, gy - 21], bot = [cx + p.x, gy - 9 - (p.lift || 0)];
    const mid = [(top[0] + bot[0]) / 2, (top[1] + bot[1]) / 2];
    const out = tubeOutline([top, mid, bot], [4.4, 4.1, 3.9], 6);
    ctx.beginPath(); pathSmooth(ctx, out, true, 0.8);
    // bacak: göğüs önlüğünden belirgin koyu gri (poz-a), aşağı doğru mavi-griye (colorpoint); dış yan gölgede
    ctx.fillStyle = linGrad(ctx, 0, top[1], 0, bot[1] + 3, [[0, C.cream2], [0.35, C.mist1], [1, C.mist2]]);
    ctx.fill();
    ctx.save(); ctx.beginPath(); pathSmooth(ctx, out, true, 0.8); ctx.clip();
    ctx.fillStyle = linGrad(ctx, mid[0] + sx * 1, 0, mid[0] + sx * 4.5, 0, [[0, "rgba(201,196,190,0)"], [1, "rgba(172,167,163,0.9)"]]);
    ctx.fillRect(mid[0] - 6, top[1] - 4, 12, bot[1] - top[1] + 8);
    ctx.restore();
    addFill(S.layers, out);
    // iki yanda iç çizgi: bacak göğüsten ve öbür bacaktan ayrı okunsun
    for (const side of [-1, 1])
      addLine(S.layers, [[bot[0] + side * 3.8, bot[1] + 1], [mid[0] + side * 4.0, mid[1]], [top[0] + side * 4.1, top[1] + 4]], 1);
  });
  paws.forEach((p) => frontPaw(ctx, S.layers, cx + p.x, G, 12, p.lift || 0, false));

  // 5) kafa (izleyiciye dönük), kulaklar
  head.draw(ctx, S);
  ears.draw(ctx, S);
  ctx.restore();
  return S.layers;
}

function overlay(img, w, pose, layers) {
  if (layers) applyLayers(img, layers);
  face.overlay(img, { world: w.draw, pose });
}

export const model = { rig, draw, overlay };

// ---- pozlar ----
export const loafFront = {
  x: 52, y: GROUND, rot: 0,
  angles: { head: 0, earN: 0, earF: 0 },
  shifts: { head: [0, 3] },
  face: { view: 1, eyeOpen: 1, mouth: 0, tongue: 0 },
  breath: 0, breathAmp: 1.5,
  front: { paws: [{ x: -7.2, lift: 0 }, { x: 7.2, lift: 0 }] },
};
