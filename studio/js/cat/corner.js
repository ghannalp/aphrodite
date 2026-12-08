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
// arka bacaklar: band (üst kenar → alt kenar) + taban izleyiciye dönük pati {x, h, w, h2}
const HIND_HI = { // üstteki (daha geride) arka bacak; foto pati (382, 1065)
  band: [
    [[-13.6, 26.4], [-23.8, 27.2], [-35.7, 26.4], [-41, 25.4], [-41, 19.6], [-35.7, 18.7], [-23.8, 17.9], [-13.6, 18.7]],
    [[-14, 14], [-17, 13.2], [-20, 11], [-21.5, 9.2], [-21.5, 4.2], [-19.4, 4], [-16.4, 5], [-14, 7]],
  ],
  paw: [{ x: -44.3, h: 22.8, w: 7.6, d: 7.2 }, { x: -22, h: 6.2, w: 5.4, d: 4.2 }],
};
const HIND_LO = { // alttaki (izleyiciye en yakın) arka bacak; foto pati (378, 1168), parmaklar açık
  band: [
    [[-12, 17], [-22, 14.6], [-30, 11.4], [-38, 9.6], [-39, 1.4], [-31, 0.6], [-21, 0.8], [-14, 1.4]],
    [[-12, 9], [-15, 8], [-17.5, 6.6], [-19.6, 5.4], [-19.8, 0.8], [-17, 0.6], [-14.6, 0.8], [-12, 1.2]],
  ],
  paw: [{ x: -44.6, h: 5.6, w: 12.2, d: 9.8 }, { x: -20.5, h: 2.6, w: 6, d: 4.4 }],
};
// ön bacaklar: sol (izleyicinin solu) yana-aşağı uzanır, pati yerde gövdenin solunda (foto 452, 1022); sağ yan
// boyunca iner, pati sağ yanda (foto 772, 1085)
const FORE_L = {
  band: [
    [[-15.5, 43], [-21, 39.6], [-26, 36.4], [-30.2, 33.8], [-29.4, 27.4], [-24.5, 29.4], [-20.4, 31.6], [-16.4, 35]],
    [[-9.4, 40], [-9.2, 28], [-8.8, 16], [-8.6, 5], [-3.4, 5], [-3.6, 16], [-3.8, 28], [-4, 38]],
  ],
  paw: [{ x: -33, h: 30.3, w: 7.2, d: 5.6 }, { x: -6, h: 2.6, w: 6.8, d: 5 }],
};
const FORE_R = {
  band: [
    [[17.4, 51], [21.6, 41.6], [23.8, 32], [25, 23.6], [19.8, 22.6], [18.2, 31.4], [16.6, 40.6], [14.6, 48]],
    [[9.4, 40], [9.2, 28], [8.8, 16], [8.6, 5], [3.4, 5], [3.6, 16], [3.8, 28], [4, 38]],
  ],
  paw: [{ x: 22.6, h: 19.6, w: 8.6, d: 6.8 }, { x: 6, h: 2.6, w: 6.8, d: 5 }],
};
// kafa: foto merkez (642, 810), gözler hattı sağa ~4° yükselir (kafa hafif sağa yatık)
// (sitCorner pozunda aynalı yazılır: shift x -0,3, açı +4)
// toplu önden oturuşun boy çarpanı: yandan oturuşta kafa merkezi zeminden 51 px (Buda oturuşunda omurga dik → 66)
export const TUCK_VS = 0.74;

const at = (part, u) => {
  const [a, b] = part.paw;
  return { x: mixN(a.x, b.x, u), h: mixN(a.h, b.h, u), w: mixN(a.w, b.w, u), d: mixN(a.d, b.d, u) };
};

/** Pati: oval (taban ya da üst), alt kenarı koyu ton; kendi kontur çizgisi. */
function paw(ctx, L, X, Y, p, sole) {
  const pts = [];
  for (let i = 0; i < 12; i++) {
    const a = (Math.PI * 2 * i) / 12;
    // tabanda parmak tarafı (dış uç) biraz geniş
    pts.push([X(p.x + (Math.cos(a) * p.w) / 2), Y(p.h + (Math.sin(a) * p.d) / 2)]);
  }
  ctx.beginPath(); pathSmooth(ctx, pts, true, 0.9);
  ctx.fillStyle = linGrad(ctx, 0, Y(p.h + p.d / 2), 0, Y(p.h - p.d / 2), sole
    ? [[0, C.mist1], [1, C.mist2]]
    : [[0, C.cream1], [0.6, C.mist1], [1, C.mist2]]);
  ctx.fill();
  addFill(L, pts);
  addLine(L, [...pts, pts[0]], 1);
}

/** Bant (bacak): üst kenar + alt kenar kapalı; dolgu kökten uca kremden pati tonuna. */
function band(ctx, L, X, Y, pts, rootX, tipX, line = true) {
  const P = pts.map(([x, h]) => [X(x), Y(h)]);
  ctx.beginPath(); pathSmooth(ctx, P, true, 0.85);
  ctx.fillStyle = linGrad(ctx, X(rootX), 0, X(tipX), 0, [[0, C.cream1], [0.65, C.cream2], [1, C.mist1]]);
  ctx.fill();
  addFill(L, P);
  if (line) {
    const n = P.length / 2;
    addLine(L, P.slice(0, n), 2); // üst kenar (kökten uca); 2 ton: bant kremden kreme, 1 ton görünmüyordu
    addLine(L, P.slice(n), 2); // alt kenar
  }
}

/** Köşe oturuşunu çizer. S: {world, pose, layers}; X/Y: kare pikseline çeviriciler. */
export function drawCorner(ctx, S, X0, Y0) {
  const pose = S.pose, F = pose.front, u = F.corner.out ?? 1;
  // fotoğraf yönünden aynala; toplu oturuşta (u 0) boy yandan oturuşla eşit olsun diye yükseklik TUCK_VS ile basılır
  const vs = lerp(TUCK_VS, 1, u);
  const X = (x) => X0(-x), Y = (h) => Y0(h * vs);
  const b = (pose.breath || 0) * (pose.breathAmp ?? 1);
  const L = S.layers;
  // nefes: göğüs-göbek yanları ~1 px genişler (Buda oturuşunda göbek açık, nefes orada görünür)
  const torso = mix(TORSO[0], TORSO[1], u).map(([x, h]) => [x * (1 + (h > 12 && h < 50 ? 0.045 * b : 0)), h + (h > 50 ? 0.5 * b : 0)]);
  const P = (pts) => pts.map(([x, h]) => [X(x), Y(h)]);

  // 1) gövde + göbek ışığı
  const tp = fluffOutline(P(torso), [{ from: 0.05, to: 0.3, amp: 0.6, n: 4 }, { from: 0.7, to: 0.95, amp: 0.6, n: 4 }], { steps: 8, seed: 53 });
  ctx.beginPath(); polyPath(ctx, tp);
  ctx.fillStyle = radGrad(ctx, X(-2), Y(lerp(30, 34, u)), 0, 25, [[0, C.cream1], [0.6, C.cream1], [0.85, C.cream2], [1, C.cream3]]);
  ctx.fill();
  ctx.save(); ctx.clip();
  // göbek: açık, yuvarlak (foto 640, 1000); sağ yan (kenara yaslı, ışıktan uzak) biraz koyu
  ctx.fillStyle = radGrad(ctx, X(-1), Y(31), 0, 7 * u + 4, [[0, "rgba(248,246,243,0.8)"], [1, "rgba(248,246,243,0)"]]);
  ctx.fillRect(X(-25), Y(50), 50, 45);
  ctx.fillStyle = linGrad(ctx, X(12), 0, X(22), 0, [[0, "rgba(201,196,190,0)"], [1, C.cream3]]);
  ctx.fillRect(X(12), Y(56), 11, 50);
  // çene altı gölgesi (kafa üstüne biner, 1–2 px hilal)
  const hm = S.world.get("head");
  const hp = xf(mul(hm, scale(HS, HS)), head.outline(1));
  for (const [dy, col] of [[2.4, C.cream2], [1.2, C.cream3]]) {
    ctx.beginPath(); polyPath(ctx, hp.map(([x, y]) => [x, y + dy])); ctx.fillStyle = col; ctx.fill();
  }
  ctx.restore();
  addFill(L, tp);

  // 2) kalça/uyluklar: göbeğin altında; üst hattı uyluk çizgisi
  const hn = P(mix(HAUNCH[0], HAUNCH[1], u));
  ctx.beginPath(); pathSmooth(ctx, hn, true, 0.85);
  ctx.fillStyle = linGrad(ctx, 0, Y(20), 0, Y(0), [[0, C.cream1], [0.6, C.cream2], [1, C.cream3]]);
  ctx.fill();
  addFill(L, hn);
  addLine(L, hn.slice(0, 5), 2);

  // 3) arka bacaklar: önce üstteki (geride), sonra alttaki (önde); tabanlar izleyiciye dönük
  for (const part of [HIND_HI, HIND_LO]) {
    const bp = mix(part.band[0], part.band[1], u);
    band(ctx, L, X, Y, bp, bp[0][0], bp[3][0]);
    paw(ctx, L, X, Y, at(part, u), u > 0.5);
  }

  // 4) kuyruk: arka bacakların önünde, zeminde (foto: sağ kalçadan sola, alt arka patiye kadar), kökü açık-mavi, ucu koyu (renk noktası)
  const tc = P(mix(TAIL[0], TAIL[1], u));
  const to = tubeOutline(tc, TAIL_R);
  ctx.beginPath(); pathSmooth(ctx, to, true, 0.8);
  ctx.fillStyle = linGrad(ctx, tc[0][0], 0, tc[tc.length - 1][0], 0, [[0, C.mist2], [0.5, C.blue1], [1, C.blue3]]);
  ctx.fill();
  addFill(L, to);
  addLine(L, [...to, to[0]], 1);

  // 5) ön sol bacak (yana uzanan) ve pati
  const fl = mix(FORE_L.band[0], FORE_L.band[1], u);
  band(ctx, L, X, Y, fl, fl[0][0], fl[3][0]);
  paw(ctx, L, X, Y, at(FORE_L, u), false);

  // 6) ön sağ bacak: gövdenin sağ yanı boyunca iner (önde)
  const fr = mix(FORE_R.band[0], FORE_R.band[1], u);
  band(ctx, L, X, Y, fr, fr[0][0], fr[3][0]);
  paw(ctx, L, X, Y, at(FORE_R, u), false);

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
    const p = at(part, u);
    out.push([Math.round(pose.x - p.x - (rows[0].length - 1) / 2), Math.round(G - p.h - (rows.length - 1) / 2), rows]);
  }
  return out;
}
