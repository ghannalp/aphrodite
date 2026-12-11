// Köşe (Buda) oturuşu — önden model, AYNASIZ (tek yanlı poz). Ölçü: kaynak-fotograflar/afrodit/poz-b.jpeg
// (1200×1600). Ölçek: kafa genişliği 147 px = 25 kare pikseli → k 0,17. Sıfır noktası: göbek ortası x 640, zemin
// y 1200 (en alt temas). Aşağıdaki noktalar [x, h] FOTOĞRAFTAKİ yönde yazılı (x sağa, h zeminden yukarı, kare
// pikseli); çizimde x AYNALANIR (X(-x)): yandan kareler sağa bakar, yandan oturan kedinin sırtı solda → köşe
// oturuşu da SOL ekran kenarına yaslı çizilir (üst gövde sola yaslanır, arka bacaklar sağa uzanır, göbek açık).
// Sağ kenar için uygulama kareleri yatay aynalar (yandan karelerdeki kural).
// pose.front.corner.out: 1 = tam Buda oturuşu (fotoğraf), 0 = toplu önden oturuş (bacaklar altında, ön patiler önde;
// sit_to_corner geçişinin başı). Ara değerler parça parça doğrusal karışım (her parçanın iki ucunda nokta sayısı eşit).
import { C } from "../palette.js";
import { pathSmooth, fluffOutline, polyPath, linGrad, radGrad, tubeOutline, xf } from "../draw.js";
import { mul, scale } from "../geom.js";
import { HS } from "./common.js";
import { addFill, addLine } from "../lines.js";
import * as head from "./parts/head.js";
import * as ears from "./parts/ears.js";

const lerp = (a, b, u) => a + (b - a) * u;
export const SINK_VS = 0.55, SINK_W = -0.12, SINK_HIND = 0.3;
export const TUCK_VS = 0.74; // toplu önden oturuşun boy çarpanı (yandan oturuşta kafa merkezi zeminden 51 px; Buda 66)
export const LIMB_R = () => ({ HIND_HI: HIND_HI.r, HIND_LO: HIND_LO.r, FORE_L: FORE_L.r, FORE_R: FORE_R.r });
export const limbAt = (name, u) => limb({ HIND_HI, HIND_LO, FORE_L, FORE_R }[name], u);
const mix = (A, B, u) => A.map((p, i) => [lerp(B[i][0], p[0], u), lerp(B[i][1], p[1], u)]);
const mixN = (a, b, u) => lerp(b, a, u);

// ---- ölçülen parçalar: [Buda (out 1), toplu (out 0)] ----
// gövde (boyundan kalçaya; kafa üstüne biner). Foto: sol yan x 548→495 (y 905→1040), sağ yan 738→768, alt 1090–1130.
const TORSO = [
  [[-11.1, 55.3], [-15.6, 50.2], [-19.6, 42.5], [-23, 34], [-24.7, 27.2], [-20.4, 18.7], [-6.8, 13.6], [8.5, 11.9], [17, 15.3],
    [21.3, 25.5], [21.8, 34], [20.4, 42.5], [16.7, 51.9], [11, 56.1], [0, 57.8]],
  [[-10.5, 59.5], [-14, 54.5], [-17, 46.5], [-18.6, 37.5], [-19.4, 28.5], [-18.6, 18], [-11.5, 10.5], [11.5, 10.5], [18.6, 18],
    [19.4, 28.5], [18.6, 37.5], [17, 46.5], [14, 54.5], [10.5, 59.5], [0, 61]],
];
// kalça + uyluklar (gövdenin altı, zemine oturan kütle). Foto: 460–745 × 1085–1205.
const HAUNCH = [
  [[-24, 22], [-13.6, 22.4], [1.7, 17], [13.6, 14.5], [17.9, 8.5], [15.3, 1], [-3.4, 0.4], [-23.8, 0.4], [-31, 6], [-30.4, 16]],
  [[-19, 20], [-10, 16], [0, 14.5], [10, 16], [19.5, 19], [21, 8], [14, 0.4], [-14, 0.4], [-21, 8], [-20.5, 14]],
];
// kuyruk (orta çizgi + yarıçap): sağ kalçadan zeminde sola uzanır, ucu alt arka patinin yanında (foto 440–720 × 1180)
const TAIL = [
  [[17, 5], [8, 2.6], [-4, 2.4], [-16, 2.6], [-26, 3.4], [-32, 5]],
  [[19.5, 5], [13, 2.4], [4, 2.2], [-5, 2.4], [-12, 3.2], [-16, 4.4]],
];
const TAIL_R = [3.0, 2.9, 2.8, 2.6, 2.3, 1.9];
// Bacaklar TÜP: orta çizgi (4 nokta) + SABİT yarıçaplar (iki uçta aynı). Eski sürüm üst/alt kenar noktalarını
// doğrusal karıştırıyordu → dönen bacak ara karelerde inceliyordu (ön sol 5,4 → 4,0 → 7,1). Şimdi orta çizgi kutupsal
// karışır (kök konumu + her parçanın boyu ve açısı), kalınlık piksel uzayında sabit kalır.
// center: [Buda, toplu] (foto yönü [x, h]); r: yarıçap (kare pikseli); paw: {dx, dh: uçtan kayma, w, d} [Buda, toplu]
const HIND_HI = { // üstteki (daha geride) arka bacak; foto pati (382, 1065)
  center: [
    [[-13.6, 22.55], [-23.8, 22.55], [-35.7, 22.55], [-41, 22.5]],
    [[-13, 13], [-16, 11], [-18.5, 9], [-20, 7.5]],
  ],
  r: [3.85, 4.4, 3.85, 2.9],
  paw: [{ dx: -3.3, dh: 0.3, w: 7.6, d: 7.2 }, { dx: -2, dh: -1.3, w: 5.4, d: 4.2 }],
};
const HIND_LO = { // alttaki (izleyiciye en yakın) arka bacak; foto pati (378, 1168), parmaklar açık
  center: [
    [[-13, 9.2], [-21.5, 7.7], [-30.5, 6], [-38.5, 5.5]],
    [[-12, 8.6], [-14.6, 7.8], [-17.2, 7.3], [-19.6, 7]],
  ],
  r: [7.8, 6.9, 5.4, 4.1],
  paw: [{ dx: -6.1, dh: 0.1, w: 12.2, d: 9.8 }, { dx: -0.9, dh: -4.4, w: 6, d: 4.4 }],
};
// ön bacaklar: sol (izleyicinin solu) yana-aşağı uzanır, pati yerde gövdenin solunda (foto 452, 1022); sağ yan
// boyunca iner, pati sağ yanda (foto 772, 1085)
const FORE_L = {
  center: [
    [[-15.95, 39], [-20.7, 35.6], [-25.25, 32.9], [-29.8, 30.6]],
    [[-6.6, 38], [-6.3, 26], [-6.1, 15], [-5.9, 6]],
  ],
  r: [3.6, 3.6, 3.4, 3.1],
  paw: [{ dx: -3.2, dh: -0.3, w: 7.2, d: 5.6 }, { dx: -0.1, dh: -3.4, w: 6.8, d: 5 }],
};
const FORE_R = {
  center: [
    [[16, 49.5], [19.1, 41.1], [21, 31.7], [22.4, 23.1]],
    [[6.4, 38], [6.2, 26], [6, 15], [5.8, 6]],
  ],
  r: [3.0, 2.9, 2.9, 2.8],
  paw: [{ dx: 0.2, dh: -3.5, w: 8.6, d: 6.8 }, { dx: 0.2, dh: -3.4, w: 6.8, d: 5 }],
};
// kafa: foto merkez (642, 810), gözler hattı sağa ~4° yükselir (kafa hafif sağa yatık)
// (sitCorner pozunda aynalı yazılır: shift x -0,3, açı +4)

/** Bacak geometrisi "ölçekli uzayda" [x, hs] (hs = h·vs; piksel = X0(-x), Y0(hs)). Kök gövdeyle aynı yolla
 * (noktayı karıştır, sonra vs ile bas), parçalar kutupsal (boy + en kısa açı) karışır → kalınlık sabit. */
function limb(part, u) {
  const vs = lerp(TUCK_VS, 1, u);
  const [A, B] = part.center.map((c, k) => c.map(([x, h]) => [x, h * (k ? TUCK_VS : 1)]));
  const root = [mixN(part.center[0][0][0], part.center[1][0][0], u), mixN(part.center[0][0][1], part.center[1][0][1], u) * vs];
  const c = [root];
  for (let i = 1; i < A.length; i++) {
    const seg = (P) => [Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]), Math.atan2(P[i][1] - P[i - 1][1], P[i][0] - P[i - 1][0])];
    const [la, aa] = seg(A), [lb, ab] = seg(B);
    let d = aa - ab; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
    const l = lerp(lb, la, u), a = ab + d * u, p = c[i - 1];
    c.push([p[0] + Math.cos(a) * l, p[1] + Math.sin(a) * l]);
  }
  const [pa, pb] = part.paw, tip = c[c.length - 1];
  const paw = {
    x: tip[0] + lerp(pb.dx, pa.dx, u), hs: tip[1] + lerp(pb.dh * TUCK_VS, pa.dh, u),
    w: lerp(pb.w, pa.w, u), d: lerp(pb.d * TUCK_VS, pa.d, u),
  };
  return { c, paw };
}

/** Pati: oval (taban ya da üst), alt kenarı koyu ton; kendi kontur çizgisi. */
function paw(ctx, L, X, Ys, p, sole) {
  const pts = [];
  for (let i = 0; i < 12; i++) {
    const a = (Math.PI * 2 * i) / 12;
    pts.push([X(p.x + (Math.cos(a) * p.w) / 2), Ys(p.hs + (Math.sin(a) * p.d) / 2)]);
  }
  ctx.beginPath(); pathSmooth(ctx, pts, true, 0.9);
  ctx.fillStyle = linGrad(ctx, 0, Ys(p.hs + p.d / 2), 0, Ys(p.hs - p.d / 2), sole
    ? [[0, C.mist1], [1, C.mist2]]
    : [[0, C.cream1], [0.6, C.mist1], [1, C.mist2]]);
  ctx.fill();
  addFill(L, pts);
  addLine(L, [...pts, pts[0]], 1);
}

// Işık (poz-b parlaklık haritasından, çizim yönünde): sol üstten. Göğüs en açık, göbek orta ton, kalça/arka bacaklar
// gölgede (foto 0–9 ölçeğinde göğüs 8–9, göbek 5–7, alt gövde 1–4, zemin teması 0–1); yana inen ön bacak açık, göbekle
// arasında kıvrım gölgesi; yana uzanan ön bacağın altı gölgeli.
const LIGHT = [-0.35, -0.6]; // ışığa doğru birim kayma (piksel uzayı, x sağa y aşağı)
const TONE = {
  fore: [[0, C.cream1], [0.65, C.cream1], [1, C.mist1]],
  hindHi: [[0, C.cream1], [0.6, C.cream2], [1, C.mist1]],
  hindLo: [[0, C.cream2], [0.6, C.cream2], [1, C.mist1]],
};

/** Bacak tüpü: orta çizgi piksel uzayında, yarıçap sabit; dolgu kökten uca; ışıktan uzak yan (alt-sağ) bir ton koyu
 * hilal (dolgu → kırp → koyu → ışığa kaydırılmış açık kopya); iki yan kenar çizgisi. */
function tube(ctx, L, X, Ys, part, lg, tone, shade = C.cream3) {
  const cp = lg.c.map(([x, hs]) => [X(x), Ys(hs)]);
  const o = tubeOutline(cp, part.r);
  const grad = () => linGrad(ctx, cp[0][0], cp[0][1], cp[3][0], cp[3][1], tone);
  ctx.beginPath(); pathSmooth(ctx, o, true, 0.85);
  ctx.fillStyle = shade; ctx.fill();
  ctx.save(); ctx.clip();
  const r = part.r.reduce((s, v) => s + v, 0) / part.r.length, k = Math.min(1.6, 0.45 * r);
  ctx.translate(LIGHT[0] * k, LIGHT[1] * k);
  ctx.beginPath(); pathSmooth(ctx, o, true, 0.85); ctx.fillStyle = grad(); ctx.fill();
  ctx.restore();
  addFill(L, o);
  const n = cp.length, kc = 5; // tubeOutline: sol kenar n, uç kapağı 5, sağ kenar n, kök kapağı 5
  addLine(L, o.slice(0, n), 2); // 2 ton: kremden kreme, 1 ton görünmüyordu
  addLine(L, o.slice(n + kc, n + kc + n), 2);
  return o;
}

/** Düşen gölge: şeklin kaydırılmış kopyası, yalnız önceden boyanmış piksellerin üstüne (source-atop). */
function castShadow(ctx, pts, dx, dy, col, clip = null) {
  ctx.save();
  if (clip) { ctx.beginPath(); pathSmooth(ctx, clip, true, 0.85); ctx.clip(); }
  ctx.globalCompositeOperation = "source-atop";
  ctx.translate(dx, dy);
  ctx.beginPath(); pathSmooth(ctx, pts, true, 0.85); ctx.fillStyle = col; ctx.fill();
  ctx.restore();
}

/** Köşe oturuşunu çizer. S: {world, pose, layers}; X/Y: kare pikseline çeviriciler. */
export function drawCorner(ctx, S, X0, Y0) {
  const pose = S.pose, F = pose.front, u = F.corner.out ?? 1;
  // fotoğraf yönünden aynala; toplu oturuşta (u 0) boy yandan oturuşla eşit olsun diye yükseklik TUCK_VS ile basılır
  const vs = lerp(TUCK_VS, 1, u);
  // sink (0..1, loaf_to_front): toplu önden oturuştan önden yatışa çöker — boy SINK_VS'e iner, gövde hafif genişler
  // (ön patiler izleyiciye doğru uzanır, göğüs alçalır; önden bakışta kısalma). Yoksa (0) çizim aynen.
  const sk = F.corner.sink ?? 0, kv = 1 - (1 - SINK_VS) * sk, kw = 1 + SINK_W * sk;
  const X = (x) => X0(-x * kw), Y = (h) => Y0(h * vs * kv), Ys = (hs) => Y0(hs * kv);
  const b = (pose.breath || 0) * (pose.breathAmp ?? 1);
  const L = S.layers;
  // nefes: göğüs-göbek yanları ~1 px genişler (Buda oturuşunda göbek açık, nefes orada görünür)
  const torso = mix(TORSO[0], TORSO[1], u).map(([x, h]) => [x * (1 + (h > 12 && h < 50 ? 0.045 * b : 0)), h + (h > 50 ? 0.5 * b : 0)]);
  const P = (pts) => pts.map(([x, h]) => [X(x), Y(h)]);
  const limbs = { hi: limb(HIND_HI, u), lo: limb(HIND_LO, u), fl: limb(FORE_L, u), fr: limb(FORE_R, u) };
  // çökerken arka kütle (kalça, arka bacaklar, kuyruk) gövdenin altına toplanır: önden yatışta görünmez
  const kb = 1 - SINK_HIND * sk, nb = (pts) => pts.map(([x, h]) => [x * kb, h]);
  if (sk) for (const k of ["hi", "lo"]) { limbs[k].c = nb(limbs[k].c); limbs[k].paw.x *= kb; limbs[k].paw.w *= lerp(1, 0.8, sk); }
  const outline = (part, lg) => tubeOutline(lg.c.map(([x, hs]) => [X(x), Ys(hs)]), part.r);

  // 1) gövde: üstten alta açık → orta ton (göğüs en açık, alt göbek kalçaya doğru koyulaşır), yanlar koyu
  const tp = fluffOutline(P(torso), [{ from: 0.05, to: 0.3, amp: 0.6, n: 4 }, { from: 0.7, to: 0.95, amp: 0.6, n: 4 }], { steps: 8, seed: 53 });
  ctx.beginPath(); polyPath(ctx, tp);
  ctx.fillStyle = linGrad(ctx, 0, Y(58), 0, Y(12), [[0, C.cream1], [0.3, C.cream1], [0.62, C.cream2], [1, C.cream3]]);
  ctx.fill();
  ctx.save(); ctx.clip();
  // yan hacim: gövdenin iki yanı koyu (yuvarlak gövde), sağ (ışıktan uzak) daha geniş
  ctx.fillStyle = linGrad(ctx, X(-26), 0, X(24), 0, [[0, C.cream3], [0.16, "rgba(222,218,212,0)"], [0.8, "rgba(222,218,212,0)"], [1, C.cream2]]);
  ctx.fillRect(X(24), Y(60), 52, 60);
  // göbek yumuşak ışığı (göğüs zaten en açık ton; ayrı göğüs ışığı denendi: piksele inince hedef gibi daire oldu)
  ctx.fillStyle = radGrad(ctx, X(-1), Y(33), 0, 3 * u + 3, [[0, "rgba(238,235,230,0.7)"], [1, "rgba(238,235,230,0)"]]);
  ctx.fillRect(X(25), Y(50), 50, 45);
  // çene altı gölgesi (kafa üstüne biner, 1–2 px hilal)
  const hm = S.world.get("head");
  const hp = xf(mul(hm, scale(HS, HS)), head.outline(1));
  for (const [dy, col] of [[2.4, C.cream2], [1.2, C.cream3]]) {
    ctx.beginPath(); polyPath(ctx, hp.map(([x, y]) => [x, y + dy])); ctx.fillStyle = col; ctx.fill();
  }
  ctx.restore();
  addFill(L, tp);

  // 2) kalça/uyluklar: gölgede (foto 2–4); üst hattı uyluk çizgisi
  const hn = P(nb(mix(HAUNCH[0], HAUNCH[1], u)));
  ctx.beginPath(); pathSmooth(ctx, hn, true, 0.85);
  ctx.fillStyle = linGrad(ctx, 0, Y(22), 0, Y(0), [[0, C.cream2], [0.55, C.cream2], [1, C.cream3]]);
  ctx.fill();
  addFill(L, hn);
  addLine(L, hn.slice(0, 5), 2);

  // 3) arka bacaklar: önce üstteki (geride), sonra alttaki (önde); tabanlar izleyiciye dönük. Üstteki bacak kalçaya ve
  // alttaki bacağın üstüne gölge düşürür (önce gölge, sonra bacağın kendisi → gölge yalnız altında kalır).
  const shHi = outline(HIND_HI, limbs.hi), SH = "rgba(172,167,163,0.75)";
  castShadow(ctx, shHi, 0.4, 2.2, SH);
  tube(ctx, L, X, Ys, HIND_HI, limbs.hi, TONE.hindHi);
  paw(ctx, L, X, Ys, limbs.hi.paw, u > 0.5);
  const lo = tube(ctx, L, X, Ys, HIND_LO, limbs.lo, TONE.hindLo);
  castShadow(ctx, shHi, 0.4, 2.2, SH, lo);
  paw(ctx, L, X, Ys, limbs.lo.paw, u > 0.5);

  // 4) kuyruk: arka bacakların önünde, zeminde (foto: sağ kalçadan sola, alt arka patiye kadar), kökü açık-mavi, ucu koyu (renk noktası)
  const tc = P(nb(mix(TAIL[0], TAIL[1], u)));
  const to = tubeOutline(tc, TAIL_R);
  ctx.beginPath(); pathSmooth(ctx, to, true, 0.8);
  ctx.fillStyle = linGrad(ctx, tc[0][0], 0, tc[tc.length - 1][0], 0, [[0, C.mist2], [0.5, C.blue1], [1, C.blue3]]);
  ctx.fill();
  addFill(L, to);
  addLine(L, [...to, to[0]], 1);

  // 5) ön bacakların düşen gölgeleri: yana inen bacak (fr) göbeğe doğru kıvrım gölgesi, yana uzanan bacak (fl) altına
  castShadow(ctx, outline(FORE_R, limbs.fr), 2.6, 1.2, C.cream3);
  castShadow(ctx, outline(FORE_L, limbs.fl), -0.6, 2.4, "rgba(172,167,163,0.7)");

  // 6) ön bacaklar + patiler
  tube(ctx, L, X, Ys, FORE_L, limbs.fl, TONE.fore);
  paw(ctx, L, X, Ys, limbs.fl.paw, false);
  tube(ctx, L, X, Ys, FORE_R, limbs.fr, TONE.fore, C.cream2);
  paw(ctx, L, X, Ys, limbs.fr.paw, false);

  // 6b) zemin teması: en alt ~2 px bir ton koyu (yastığa basan kütle; foto en alt sıralar 0–1)
  ctx.save();
  ctx.globalCompositeOperation = "source-atop";
  ctx.fillStyle = linGrad(ctx, 0, Y0(3), 0, Y0(0), [[0, "rgba(172,167,163,0)"], [0.45, "rgba(172,167,163,0.85)"], [1, C.cream4]]);
  ctx.fillRect(0, Y0(3), 112, 3.2);
  ctx.restore();

  // 7) kafa ve kulaklar
  head.draw(ctx, S);
  ears.draw(ctx, S);
}

/** Taban yastıkçıkları (overlay damgası): yalnız Buda oturuşunda (out > 0,5) arka patilerde. [x0, y0, satırlar] */
const PADS_BIG = [".p.p.p.", "p.....p", "..ppp..", ".ppppp.", "..ppp.."];
const PADS_SMALL = ["p.p.p", ".....", ".ppp.", ".ppp."];
export function cornerPads(pose) {
  const u = pose.front.corner.out ?? 1;
  if (u <= 0.5) return [];
  const G = pose.y;
  const out = [];
  for (const [part, rows] of [[HIND_HI, PADS_SMALL], [HIND_LO, PADS_BIG]]) {
    const p = limb(part, u).paw;
    out.push([Math.round(pose.x - p.x - (rows[0].length - 1) / 2), Math.round(G - p.hs - (rows.length - 1) / 2), rows]);
  }
  return out;
}
