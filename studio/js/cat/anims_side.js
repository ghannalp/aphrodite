// v1 animasyonları (yandan). Pozlar poses_side.js'te (kullanıcı onaylı, 2026-12-07).
// Kurallar: boşta döngüler sakin (nefes 1 px, kuyruk/kulak yavaş ve seyrek); her döngünün ilk karesi temel poz
// (geçişler buna bağlanır); yürümede ayak kaymaz (yerdeki pati karede tam dx kadar geri gider).
import { sampleFrames, procFrames, GROUND_POINT } from "../anim.js";
import { stand, sit, loaf, sleep, sleepCurl, sleepSide } from "./poses_side.js";
import { easeIn, easeInOut, easeInOutSoft, lerpPose, linear, sampleAnimation } from "../pose.js";
import { GROUND, rig } from "./rig_side.js";
import { worldTransforms } from "../rig.js";
import { apply } from "../geom.js";

const G = GROUND - 0.5;
const TAU = Math.PI * 2;

/** Pozun kopyası + açılara eklenen farklar (sıfır farkla birebir temel poz döner). */
function withAngles(base, add, extra = {}) {
  const p = structuredClone(base);
  for (const [k, v] of Object.entries(add)) {
    if (v === 0 && !(k in p.angles)) continue; // sıfır fark pozu değiştirmesin (uç kareler birebir aynı kalsın)
    p.angles[k] = (p.angles[k] || 0) + v;
  }
  return Object.assign(p, extra);
}

/** Hızlı yükselen, yavaş sönen tek seğirme (0..1); t0'da başlar. */
function flick(t, t0, rise = 0.1, fall = 0.35) {
  const d = t - t0;
  if (d <= 0 || d >= rise + fall) return 0;
  return d < rise ? easeInOut(d / rise) : 1 - easeInOut((d - rise) / fall);
}

/**
 * Kulak kıpırtısı (eki-2: 1:1'de fark edilsin): ÇİFT seğirme — 0,28 sn arayla iki hızlı kıpırtı; kulak kapağı
 * dönerek 2–3 px kalkar, kafa sese doğru hafifçe eğilir. t0'da başlar, ~0,9 sn sürer; dışında tüm farklar 0.
 */
function earTwitch(t, t0, strength = 1) {
  const e = flick(t, t0, 0.07, 0.16) + flick(t, t0 + 0.28, 0.07, 0.22);
  const tilt = flick(t, t0 - 0.05, 0.18, 0.7);
  return {
    earN: 34 * e * strength, earLiftN: 2.2 * e * strength,
    earF: 18 * e * strength, earLiftF: 1.2 * e * strength,
    head: -4 * tilt * strength,
  };
}

// ---------------------------------------------------------------------------------------------
// Yürüme: kedinin yanal sıralı yürüyüşü (lateral sequence walk). Ayak sırası: yakın arka → yakın ön → uzak arka →
// uzak ön, aralarında çeyrek döngü. Her bacak döngünün 2/3'ünde yerde (temas → yük alma → itme), 1/3'ünde havada
// (salınım). Yerdeki pati karede tam dx kadar geri gider; pencere dx kadar ileri gittiği için ekranda sabit kalır.
export const WALK = {
  N: 12,          // kare / döngü (12 fps → 1 sn)
  dx: 2,          // kare başına ileri kayma (px)
  stance: 8,      // yerde geçen kare aralığı (9 karede pati yerde: 0..8)
  headDown: 12,   // kafa öne-aşağı eğik (derece)
  neckDown: 4,
  get stride() { return this.N * this.dx; },               // 24 px
  get reach() { return this.stance * this.dx; },           // yerdeyken patinin karede gittiği yol: 16 px
  // bacak: [faz kayması (kare), basma alanının ortası x, zemin y, salınım yüksekliği]
  legs: {
    hn: [0, 22.3, G, 3.0],
    fn: [3, 75.4, G, 3.5],
    hf: [6, 27.8, G - 1, 2.6],
    ff: [9, 72.5, G - 1, 3.0],
  },
};

function walkPose(f, sniff = null) {
  const { N, dx, stance, reach, legs } = WALK;
  const p = structuredClone(stand);
  for (const [leg, [off, x0, gy, lift]] of Object.entries(legs)) {
    const k = (((f - off) % N) + N) % N;
    const L = p.legs[leg];
    const back = x0 - reach / 2, front = x0 + reach / 2;
    const hind = leg[0] === "h";
    if (k <= stance) {
      // yerde: temas (öne) → itme (arkaya); karede tam dx geri
      L.paw = [front - dx * k, gy];
      L.onGround = true;
      if (hind) L.hock = 6 + 16 * (k / stance); // ayak geride kaldıkça topuk açılır
      L.pawAng = 0;
    } else {
      // salınım: pati kalkar, öne taşınır, yumuşak iner
      const u = (k - stance) / (N - stance);
      const s = Math.sin(Math.PI * u);
      L.paw = [back + (front - back) * easeInOut(u), gy - lift * s];
      L.onGround = false;
      if (hind) { L.hock = 22 + (6 - 22) * u + 22 * s; L.pawAng = 28 * s; }
      else L.pawAng = 42 * s; // ön bilek kıvrılır
    }
  }
  // kafa: yan profil, öne ve hafif yere bakar (Afrodit yürürken hiç izleyiciye bakmazdı)
  p.angles.head += WALK.headDown;
  p.angles.neck += WALK.neckDown;
  if (sniff) { p.angles.head += sniff.head; p.angles.neck += sniff.neck; }
  // gövde: her basışta çok hafif yaylanma; baş sabit kalmaya çalışır; kuyruk yavaşça salınır
  const ph = (TAU * f) / N;
  p.y += 0.45 * Math.sin(2 * ph);
  p.angles.neck += 1.2 * Math.sin(2 * ph + 0.8);
  p.angles.tail2 += 2 * Math.sin(ph);
  p.angles.tail3 += 3 * Math.sin(ph - 0.5);
  p.angles.tail5 += 4 * Math.sin(ph - 1.0);
  return p;
}

const walk = () => ({
  name: "walk", view: "side", loop: true,
  frames: Array.from({ length: WALK.N }, (_, f) => ({
    pose: walkPose(f), ms: Math.round(1000 / 12), ax: GROUND_POINT[0], ay: GROUND_POINT[1], dx: WALK.dx,
  })),
});

// Koklayarak yürüme (walk çeşidi): 3 adım döngüsü (3,6 sn, 10 fps → walk'tan biraz yavaş). 1. döngüde kafa iner
// (burun yere yakın), 2.'de yerde kısa koklama kıpırtıları, 3.'de kalkar. İlk kare walk'un ilk karesiyle aynı poz
// (variants kuralı: çeşitler dikişsiz değişir).
const SNIFF = { cycles: 3, fps: 10, head: 16, neck: 14 };
function sniffAmount(f) {
  const N = WALK.N * SNIFF.cycles, u = f / N;
  const down = u < 1 / 3 ? easeInOut(u * 3) : u < 2 / 3 ? 1 : 1 - easeInOut((u - 2 / 3) * 3);
  // koklama: kafa yerdeyken burun 3 kez kısa iner-kalkar
  const bob = u > 0.36 && u < 0.64 ? Math.max(0, Math.sin(((u - 0.36) / 0.28) * Math.PI * 3)) : 0;
  return { head: SNIFF.head * down + 5 * bob, neck: SNIFF.neck * down };
}
const walkSniff = () => {
  const n = WALK.N * SNIFF.cycles;
  return {
    name: "walk_sniff", view: "side", loop: true,
    frames: Array.from({ length: n }, (_, f) => {
      const a = sniffAmount(f);
      return { pose: walkPose(f % WALK.N, a.head || a.neck ? a : null), ms: Math.round(1000 / SNIFF.fps), ax: GROUND_POINT[0], ay: GROUND_POINT[1], dx: WALK.dx };
    }),
  };
};

// ---------------------------------------------------------------------------------------------
// Ayakta boşta: 12 sn döngü. Nefes 4 sn'de bir, kuyruk ucu tek yavaş salınım, bir kez kısa kulak kıpırtısı.
function standIdlePose(t) {
  const breath = 0.5 - 0.5 * Math.cos((TAU * t) / 4);
  const w = Math.sin((TAU * t) / 12);
  return withAngles(stand, { tail4: 4 * w, tail5: 7 * Math.sin((TAU * t) / 12 - 0.6) + 7 * Math.sin(0.6), ...earTwitch(t, 6.8, 0.8) }, { breath });
}

/** Göz kırpma eğrisi: t0'dan dur sn boyunca 0 → 1 (kapalı) → 0. */
function blinkCurve(t, t0 = 0.1, dur = 0.38) {
  const u = (t - t0) / dur;
  return u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u);
}
/** Boşta döngünün ilk karesinden göz kırpma (0,6 sn); uçlar birebir ilk kare. */
const blinkOf = (idleFrame0) => (t) => {
  const p = structuredClone(idleFrame0);
  const c = blinkCurve(t);
  if (c > 0) p.face = { ...p.face, eyeOpen: 1 - c };
  return p;
};

// ---------------------------------------------------------------------------------------------
// Ayakta → oturma (1,8 sn). Kalça önce iner ve öne gelir, arka patiler iki adımda (yakın, sonra uzak) gövdenin
// altına basar, ön patiler küçük bir adımla geri çekilir; kuyruk en son dolanır. Patiler yerde kaymaz: her
// pati yalnız kalkıkken yer değiştirir.
const SIT_T = 1.8;
const clamp01 = (u) => Math.max(0, Math.min(1, u));
const phase = (t, a, b) => easeInOut(clamp01((t - a) / (b - a)));
/** Patiyi kaldırıp taşı: u 0..1 adım ilerlemesi; yay yüksekliği lift. */
function stepPaw(from, to, u, lift) {
  return [from[0] + (to[0] - from[0]) * u, from[1] + (to[1] - from[1]) * u - lift * Math.sin(Math.PI * u)];
}
// ayakta bileğin (wristAt) oturmadaki karşılığı: pawAng 0'da bilek = pati üstü (-1,6; -3,2)
const SIT_WRIST = [-1.6, -3.2];
function standToSitPose(t) {
  if (t <= 0) return structuredClone(stand);
  if (t >= SIT_T) return structuredClone(sit);
  const T = SIT_T;
  const body = phase(t, 0.1 * T, 0.95 * T);            // kalça iner, omurga dikleşir
  const p = lerpPose(stand, sit, body, linear);
  const tail = phase(t, 0.45 * T, T);                   // kuyruk geç gelir, en son patilerin önüne dolanır
  for (const k of ["tail0", "tail1", "tail2", "tail3", "tail4", "tail5"]) p.angles[k] = stand.angles[k] + (sit.angles[k] - stand.angles[k]) * tail;
  // kuyruk gövdenin içinden değil, geriye ve aşağı süpürülüp yerden öne dolanır (açı −116 → −180 geri → −270 aşağı → −356 ön)
  if (tail < 1) p.angles.tail0 = stand.angles.tail0 + (sit.angles.tail0 - 360 - stand.angles.tail0) * tail;
  // süpürürken kuyruk yukarı kıvrılır (karenin sol kenarından taşmasın)
  const curlUp = Math.sin(Math.PI * tail);
  for (const [k, a] of [["tail1", 16], ["tail2", 34], ["tail3", 40], ["tail4", 30], ["tail5", 18]]) p.angles[k] += a * curlUp;
  for (const k of ["tail0", "tail1", "tail2", "tail3", "tail4", "tail5"]) p.shifts[k] = [0, 1].map((i) => (stand.shifts[k]?.[i] ?? 0) + ((sit.shifts[k]?.[i] ?? 0) - (stand.shifts[k]?.[i] ?? 0)) * tail);
  p.tailFront = tail > 0.8;
  // adımlar: [bacak, başla, bitir, yay]
  const steps = { hn: [0.12, 0.5, 4], hf: [0.38, 0.72, 3.4], fn: [0.5, 0.78, 2.6], ff: [0.62, 0.9, 2.2] };
  for (const [leg, [a, b, lift]] of Object.entries(steps)) {
    const u = phase(t, a * T, b * T);
    const L = p.legs[leg];
    L.paw = stepPaw(stand.legs[leg].paw, sit.legs[leg].paw, u, lift);
    L.state = u < 0.5 ? stand.legs[leg].state : sit.legs[leg].state;
    if (leg[0] === "f") L.wristAt = [0, 1].map((i) => stand.legs[leg].wristAt[i] + (SIT_WRIST[i] - stand.legs[leg].wristAt[i]) * body);
    L.pawAng = (leg[0] === "f" ? 30 : 20) * Math.sin(Math.PI * u);
  }
  return p;
}
const sitToStandPose = (t) => standToSitPose(SIT_T - t);

// ---------------------------------------------------------------------------------------------
// Ayakta → yürüme (14 kare, 12 fps ≈ 1,17 sn). Kafa öne-aşağı iner; kedi yavaşça hızlanır (kare başına dx 0 → 1 → 2) ve
// patiler yürüyüş sırasıyla birer adım atar: uzak arka (küçük), uzak ön, yakın arka (son karede basar), yakın ön
// (son karelerde kalkar; yürümenin ilk karesinde zaten havada). Patiler yalnız kalkıkken yer değiştirir: yerdeki pati
// ekranda sabit (poz x'i = dünya x'i − o ana kadarki toplam dx). Son kare walk'un ilk karesiyle aynı poz.
const S2W_N = 14;
const S2W_DX = [0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 2, 2, 2, 0];   // kare i gösterilip geçince ileri kayma
const S2W_W = S2W_DX.reduce((a, d, i) => (a.push(a[i] + d), a), [0]);  // kare i'ye kadar toplam
// adımlar (kare): [başla, bitir, yay px]
const S2W_STEPS = { hf: [3, 6, 2.2], ff: [6, 10, 3], hn: [9, 14, 3] };
function standToWalkPose(t) {
  const W0 = walkPose(0);
  const i = Math.round(t * 12);
  if (i <= 0) return structuredClone(stand);
  if (i >= S2W_N) return W0;
  const body = easeInOut(clamp01(i / S2W_N));
  const p = lerpPose(stand, W0, body, linear);
  const W = S2W_W[i], Wend = S2W_W[S2W_N];
  for (const leg of ["hf", "ff", "hn", "fn"]) {
    const L = p.legs[leg], from = stand.legs[leg].paw, to = W0.legs[leg].paw;
    const hind = leg[0] === "h";
    if (leg === "fn") {
      // son karelerde kalkar: walk'un ilk karesindeki salınımın başı
      const u = clamp01((i - 12) / 2);
      const wx = from[0] + (to[0] + Wend - from[0]) * easeInOut(u);
      L.paw = [wx - W, from[1] + (to[1] - from[1]) * Math.sin((Math.PI / 2) * u)];
      L.pawAng = W0.legs.fn.pawAng * u;
      L.onGround = u === 0;
      continue;
    }
    const [a, b, lift] = S2W_STEPS[leg];
    const u = clamp01((i - a) / (b - a));
    const [wx, y] = stepPaw([from[0], from[1]], [to[0] + Wend, to[1]], easeInOut(u), lift);
    L.paw = [wx - W, y];
    const sw = Math.sin(Math.PI * u);
    L.pawAng = (hind ? 22 : 36) * sw;
    L.onGround = u <= 0 || u >= 1;
    if (hind) L.hock = stand.legs[leg].hock + (W0.legs[leg].hock - stand.legs[leg].hock) * body + 16 * sw;
  }
  return p;
}

// ---------------------------------------------------------------------------------------------
// G2: loaf (ekmek gibi yatış) + uyanma zinciri. Zincir: sleep → sleep_to_loaf → loaf_idle → loaf_to_sit → sit_idle
// → sit_to_stand. Uykuya dalış tersi: loaf_to_sleep. Hepsi yavaş (sakin varsayılan).

// Loaf boşta: 12 sn döngü, nefes 4 sn, kuyruk ucu (öne dolanmış) çok yavaş, bir kez kulak kıpırtısı.
function loafIdlePose(t) {
  const breath = 0.5 - 0.5 * Math.cos((TAU * t) / 4);
  const w = Math.sin((TAU * t) / 12);
  return withAngles(loaf, { tail4: 3 * w, tail5: 6 * Math.sin((TAU * t) / 12 - 0.6) + 6 * Math.sin(0.6), ...earTwitch(t, 7.8, 0.7) }, { breath });
}

// Oturma → loaf (2,4 sn). Göğüs alçalır, ön patiler sırayla birer adımla öne gelir ve havadayken göğüs altına kıvrılır
// (curl), arka taraf yerinde iner; kuyruk en son yeni yerine dolanır.
export const LOAF_T = 2.4;
export function sitToLoafPose(t) {
  if (t <= 0) return structuredClone(sit);
  if (t >= LOAF_T) return structuredClone(loaf);
  const T = LOAF_T;
  const body = phase(t, 0.08 * T, 0.92 * T);
  const p = lerpPose(sit, loaf, body, linear);
  const tail = phase(t, 0.5 * T, T);
  for (const k of ["tail0", "tail1", "tail2", "tail3", "tail4", "tail5"]) p.angles[k] = sit.angles[k] + (loaf.angles[k] - sit.angles[k]) * tail;
  for (const k of ["tail0"]) p.shifts[k] = [0, 1].map((i) => (sit.shifts[k]?.[i] ?? 0) + ((loaf.shifts[k]?.[i] ?? 0) - (sit.shifts[k]?.[i] ?? 0)) * tail);
  const steps = { ff: [0.22, 0.56, 2.4], fn: [0.42, 0.78, 2.8] };
  for (const [leg, [a, b, lift]] of Object.entries(steps)) {
    const u = phase(t, a * T, b * T);
    const L = p.legs[leg];
    L.paw = stepPaw(sit.legs[leg].paw, loaf.legs[leg].paw, u, lift);
    L.state = u < 0.5 ? sit.legs[leg].state : loaf.legs[leg].state;
    L.pawAng = 26 * Math.sin(Math.PI * u);
  }
  return p;
}
export const loafToSitPose = (t) => sitToLoafPose(LOAF_T - t);

// Loaf → uyku (4 sn). Göz kapakları ağırlaşır (iki yavaş kırpma, sonra kapanır), sonra kafa yavaşça öne-aşağı iner,
// ön patiler kıvrık hâlde öne uzanır, nefes derinleşir.
const DOZE_T = 4;
function eyesDoze(t, T) {
  // 1 → yarı kapalı kırpmalar → kapalı
  const u = t / T;
  const droop = phase(u, 0.0, 0.7) * 0.55 + phase(u, 0.55, 0.85) * 0.45;
  const blink = 0.35 * Math.max(0, Math.sin(Math.PI * clamp01((u - 0.12) / 0.12))) + 0.3 * Math.max(0, Math.sin(Math.PI * clamp01((u - 0.34) / 0.14)));
  return clamp01(1 - droop - blink * (1 - droop));
}
function loafToSleepPose(t) {
  if (t <= 0) return structuredClone(loaf);
  if (t >= DOZE_T) return structuredClone(sleep);
  const T = DOZE_T;
  const p = lerpPose(loaf, sleep, phase(t, 0.35 * T, T), linear);
  p.face = { ...p.face, eyeOpen: eyesDoze(t, T) };
  // kafa önce birkaç derece "düşer", toparlanır, sonra iner (uyuklama başı)
  const nod = Math.max(0, Math.sin(Math.PI * clamp01((t - 0.3 * T) / (0.18 * T))));
  p.angles.head += 6 * nod;
  return p;
}
// Uyku → loaf (3,6 sn, uyanma). Önce kulak kıpırdar, kafa kalkar, gözler önce yarı sonra tam açılır; patiler
// geri toplanır.
const WAKE_T = 3.6;
function sleepToLoafPose(t) {
  if (t <= 0) return structuredClone(sleep);
  if (t >= WAKE_T) return structuredClone(loaf);
  const T = WAKE_T;
  const p = lerpPose(sleep, loaf, phase(t, 0.15 * T, 0.85 * T), linear);
  const ear = earTwitch(t, 0.05 * T, 0.8);
  for (const [k, v] of Object.entries(ear)) p.angles[k] = (p.angles[k] ?? 0) + v;
  const open = 0.5 * phase(t, 0.3 * T, 0.5 * T) + 0.5 * phase(t, 0.68 * T, 0.9 * T);
  p.face = { ...p.face, eyeOpen: open };
  p.legs.fn.paw = [0, 1].map((i) => sleep.legs.fn.paw[i] + (loaf.legs.fn.paw[i] - sleep.legs.fn.paw[i]) * phase(t, 0.45 * T, T));
  p.legs.ff.paw = [0, 1].map((i) => sleep.legs.ff.paw[i] + (loaf.legs.ff.paw[i] - sleep.legs.ff.paw[i]) * phase(t, 0.55 * T, T));
  return p;
}

// ---------------------------------------------------------------------------------------------
// Yön değiştirme (turn, 2 sn, 12 fps) — 3. tur. Anahtar poz şeridi kullanıcı onaylı (2026-12-10, `82e9e22`).
// Önceki iki deneme reddedildi: v1 "kendi ekseninde dönen 3B cisim", v2 (ortada tam önden kare) "sağa-sola yalpalıyor".
// Bu sürümde tam önden kare YOK: kafa yalnız profilde (face.flip ile omzun üstünden geriye bakar), yönü tek kez değişir
// ve ekranda hep sola ilerler. Gövde C gibi kıvrılır (kafa kalçanın yanına gelir), ön patiler çaprazlamadan yan adımla
// gelir, arka taraf sonra dolanır.
//   K0 ayakta (sağa) · K1 omzun üstünden geriye bakış · K2 C kıvrımı (kafa kalçanın üstünde, ön patiler gövde altında)
//   K3 aynalı çizim: ön taraf sola dönmüş, arka taraf sağda dolanıyor · K4 son arka adım · K5 aynalı ayakta
// Kafa yalnız BOYUN AÇISIYLA yer değiştirir (K1 hariç; onaylı K1'de kafa x 64'e çekili) → kopma / ense çıkıntısı yok.
// Bacak x'leri EKRAN koordinatı; poza sıkışma öncesi koordinata çevrilip yazılır. B pozlarında (aynalı çizim) ekran
// x'i → model x'i: 97 − x.
const TURN_PA = 24, TURN_PB = 78;                      // 1. yarı sağrı, 2. yarı göğüs çevresinde sıkışır
const TURN_AX = 97;                                    // sürekli ayna: x → 97 − x
const TURN_MIRROR = 2 * GROUND_POINT[0];               // piksel aynası: sütun i ← 96 − i (uygulamanın aynası)
const clampU = (u) => Math.max(0, Math.min(1, u));

/**
 * Anahtar/ara poz. Sayısal parametreler ara karelerde yumuşakça karışır; mir (aynalı çizim) ve flip (kafa geriye)
 * ikili. headW: kafanın `head` x'ine çekilme oranı (yalnız K1'de 1). legs: {bacak: [ekran x, kalkma px, pawAng?]}.
 */
export function turnKey({ mir = false, s = 1, head = 64, headW = null, dy = 0, flip = false, neck = 0, y = 0, legs = {}, tail = [0, 0], tuck = [0, 0], view = 0 }) {
  const p = structuredClone(stand);
  const pivot = mir ? TURN_PB : TURN_PA;
  const toModel = (x) => (mir ? TURN_AX - x : x);
  p.squash = { cx: pivot, sx: s, headDy: dy };
  if (headW) { p.squash.headTo = toModel(head); p.squash.headW = headW; }
  if (mir) p.pixMirror = TURN_MIRROR;
  p.face = { ...p.face, view, flip };
  p.angles.neck += neck;
  p.y += y;
  // kafa yerinden alınınca ense ucu açıkta kalmasın: boyun gövdeye gömülür (kafa yüksekliği dy'den, aynı kalır)
  const [nx, ny] = p.shifts.neck || [0, 0];
  p.shifts.neck = [nx + tuck[0], ny + tuck[1]];
  p.squash.headDy -= tuck[1];
  p.tailW = Math.pow(s, -0.8);
  p.legW = 1 / Math.sqrt(s);
  p.foreW = p.foreW.map((v) => v / Math.sqrt(s));
  p.thigh = 1 / Math.sqrt(s);
  for (const [leg, [x, lift = 0, ang]] of Object.entries(legs)) {
    const L = p.legs[leg];
    L.paw = [pivot + (toModel(x) - pivot) / s, stand.legs[leg].paw[1] - lift];
    if (lift > 0) L.pawAng = ang ?? (leg[0] === "f" ? 30 : 18);
  }
  const [tdx, trise] = tail;
  p.shifts.tail0 = [(stand.shifts.tail0?.[0] ?? 0) + tdx, stand.shifts.tail0?.[1] ?? 0];
  p.angles.tail0 += trise;
  return p;
}

// Onaylı anahtarların parametreleri (şerit `local/onizleme/turn-anahtar.png`) + iki KÖPRÜ pozu (onaylı şeritte yok):
// ayna değişimi (A → B) kafa ve kuyruk ekranda aynı yerdeyken olur. A köprüsünde gövde en kıvrık (kafa gövdenin
// ortasında), B köprüsünde ön taraf aynalı ama kafa hâlâ ortada (boyun gömülü, `tuck`); iki yarıda kuyruk dibi ortaya
// kayar ve dikleşir → değişim karesinde siluetler %76 örtüşür (yalnız anahtarlarla %52 idi, kafa 22 px sıçrıyordu).
// t: kare zamanı (sn, 12 fps → kare = t·12). head: kafanın çekildiği ekran x'i (headW oranında).
const KF = (f) => f / 12;
const LEGS_A2 = { fn: [56], ff: [52], hn: [21], hf: [26] };
const TURN_K = [
  { t: 0, mir: false, flip: false, s: 1, neck: 0, y: 0, dy: 0, tuck: [0, 0], head: 64, headW: 0, tail: [0, 0] },
  { t: KF(6), mir: false, flip: true, s: 0.85, neck: 2, y: 0, dy: -1, tuck: [-4, 3], head: 64, headW: 1, tail: [0, 6],
    legs: { fn: [65, 3], ff: [61], hn: [20.1], hf: [27] } },
  { t: KF(10), mir: false, flip: true, s: 0.66, neck: -73, y: 1, dy: 0, tuck: [0, 0], head: 64, headW: 0, tail: [3, 6],
    legs: LEGS_A2 },
  { t: KF(12), bridge: true, mir: false, flip: true, s: 0.42, neck: -80, y: 1, dy: 0, tuck: [0, 0], head: 64, headW: 0, tail: [20, 25] },
  { t: KF(13), bridge: true, mir: true, flip: false, s: 0.45, neck: -40, y: 1, dy: 3, tuck: [-4, 3], head: 38, headW: 1, tail: [20, 25] },
  { t: KF(16), mir: true, flip: false, s: 0.7, neck: -33, y: 1, dy: 0, tuck: [0, 0], head: 38, headW: 0, tail: [3, 6],
    legs: { fn: [24], ff: [29], hn: [56, 3], hf: [52] } },
  { t: KF(21), mir: true, flip: false, s: 0.85, neck: -6, y: 0, dy: 0, tuck: [0, 0], head: 38, headW: 0, tail: [0, 6],
    legs: { fn: [24.3], ff: [30.5], hn: [76.9], hf: [64, 2.5] } },
  { t: KF(27), mir: true, flip: false, s: 1, neck: 0, y: 0, dy: 0, tuck: [0, 0], head: 38, headW: 0, tail: [0, 0] },
];
const TURN_CUT = 4;                                     // B yarısının ilk anahtarı
const keyPose = ({ mir, flip, s, neck, y, dy, tuck, headW, tail, legs }) => turnKey({ mir, flip, s, neck, y, dy, tuck, headW, tail, legs });
/** Onaylı 6 anahtar poz (K0–K5), şeritteki hâliyle (köprüler hariç). */
export const TURN_KEYS = [
  structuredClone(stand),
  ...TURN_K.filter((k, i) => i > 0 && i < TURN_K.length - 1 && !k.bridge).map(keyPose),
  { ...structuredClone(stand), pixMirror: TURN_MIRROR },
];
export const TURN_T = TURN_K.at(-1).t;

// Gövde parametreleri: her yarıda yumuşak eğri (Catmull-Rom, aşma yok); uçlarda (K0, K5) hız 0 → ayakta duruştan
// yavaşça çıkar, yavaşça oturur. Değişim (A köprüsü → B köprüsü) tek karede, hareket sürerken olur.
const TURN_NUM = ["s", "neck", "y", "dy", "tuck.0", "tuck.1", "head", "headW", "tail.0", "tail.1"];
const getN = (k, path) => path.split(".").reduce((o, i) => o[i], k);
function hermite(keys, path, t) {
  let i = 0;
  while (i < keys.length - 2 && keys[i + 1].t <= t) i++;
  const k0 = keys[i], k1 = keys[i + 1];
  const v = (j) => getN(keys[j], path);
  const slope = (a, b) => (v(b) - v(a)) / (keys[b].t - keys[a].t);
  const tan = (j) => {
    if (j === 0 || j === keys.length - 1) {
      if (keys[j].t === 0 || keys[j].t === TURN_T) return 0;
      return 0.5 * (j === 0 ? slope(0, 1) : slope(j - 1, j));
    }
    const a = slope(j - 1, j), b = slope(j, j + 1);
    return a * b <= 0 ? 0 : (v(j + 1) - v(j - 1)) / (keys[j + 1].t - keys[j - 1].t);
  };
  const h = k1.t - k0.t, u = clampU((t - k0.t) / h);
  const u2 = u * u, u3 = u2 * u;
  return (2 * u3 - 3 * u2 + 1) * v(i) + (u3 - 2 * u2 + u) * h * tan(i) + (-2 * u3 + 3 * u2) * v(i + 1) + (u3 - u2) * h * tan(i + 1);
}

// Pati adımları (ekran x): [başla sn, bitir sn, hedef x, yay px]. Pati yalnız kalkıkken yer değiştirir (yerde kaymaz).
// A yarısı (K0–K2): uzak ön küçük adım → yakın ön büyük yan adım (K1'de havada) → uzak ön gövde altına → arka
// patiler kıpırdanır. B yarısı (K3–K5): her pati, değişimde ekranda aynı yerde duran patinin yerinden başlar (sıçrama
// yok); yakın arka dolanır (K3'te kalkık), uzak arka K4'te havada, ön patiler son küçük adımla aynalı duruşa.
const pX = (leg) => stand.legs[leg].paw[0];
const TURN_STEPS_A = {
  ff: [pX("ff"), [[0.04, 0.27, 61, 2.4], [0.6, 0.82, 52, 2.4]]],
  fn: [pX("fn"), [[0.27, 0.62, 56, 3.2]]],
  hf: [pX("hf"), [[0.45, 0.6, 26, 1.2]]],
  hn: [pX("hn"), [[0.64, 0.8, 21, 1.2]]],
};
const MIR_END = (leg) => TURN_AX - pX(leg);             // aynalı ayaktaki ekran x'i
const TURN_STEPS_B = {
  hn: [56, [[1.17, 1.58, MIR_END("hn"), 3]]],
  hf: [52, [[1.48, 1.88, MIR_END("hf"), 2.5]]],
  fn: [21, [[1.84, 2, MIR_END("fn"), 1.4]]],
  ff: [26, [[1.98, 2.16, MIR_END("ff"), 1.4]]],
};
function stepAt([x, steps], t) {
  for (const [a, b, to, h] of steps) {
    if (t >= b) { x = to; continue; }
    if (t > a) { const v = (t - a) / (b - a); const lift = Math.sin(Math.PI * v); return [x + (to - x) * easeInOut(v), h * lift, (h > 2 ? 30 : 16) * lift]; }
    break;
  }
  return [x, 0, 0];
}

// Kafanın geriye dönüşü (flip): K0–K1 arasında tek karede, profilden profile (izleyiciye dönük ara yüz YOK).
const TURN_FLIP_T = 0.25;
function turnPose(t) {
  if (t <= 0) return structuredClone(TURN_KEYS[0]);
  if (t >= TURN_T) return structuredClone(TURN_KEYS.at(-1));
  const B = t >= TURN_K[TURN_CUT].t - 1e-9;
  const keys = B ? TURN_K.slice(TURN_CUT) : TURN_K.slice(0, TURN_CUT);
  const n = Object.fromEntries(TURN_NUM.map((k) => [k, hermite(keys, k, t)]));
  const steps = B ? TURN_STEPS_B : TURN_STEPS_A;
  const legs = Object.fromEntries(Object.entries(steps).map(([leg, plan]) => [leg, stepAt(plan, t)]));
  const flip = B ? false : t >= TURN_FLIP_T;
  return turnKey({
    mir: B, flip, s: n.s, neck: n.neck, y: n.y, dy: n.dy, tuck: [n["tuck.0"], n["tuck.1"]],
    head: n.head, headW: Math.max(0, Math.min(1, n.headW)), tail: [n["tail.0"], n["tail.1"]], legs,
  });
}

// ---------------------------------------------------------------------------------------------
// G3: esneme, pati yalama, gerinme. Hepsi tek seferlik mikro: ilgili boşta döngünün ilk karesiyle başlar ve biter
// (uç kareler birebir). Patiler yalnız kalkıkken yer değiştirir. Ölçüler `local/olcum/geo.mjs` (kafa/ağız/omuz).
const lerpN = (a, b, u) => a + (b - a) * u;
const lerp2 = (a, b, u) => [lerpN(a[0], b[0], u), lerpN(a[1], b[1], u)];
/** a..b arasında 0→1, c..d arasında 1→0 (yumuşak tepe). */
const hump = (t, a, b, c, d) => phase(t, a, b) * (1 - phase(t, c, d));
/** Açılara fark ekle (pozu yerinde değiştirir). */
function addAngles(p, add) { for (const [k, v] of Object.entries(add)) p.angles[k] = (p.angles[k] ?? 0) + v; }
/** Uç karelerde idle0'ın birebir kopyası, arada fn(t, p) ile değiştirilmiş kopya. */
const micro = (idle0, T, fn) => (t) => {
  if (t <= 0 || t >= T) return structuredClone(idle0);
  const p = structuredClone(idle0);
  fn(t, p);
  return p;
};

// Oturarak esneme (2,8 sn): derin nefes alırken kafa kalkar, gözler kısılır, ağız kocaman açılır (kulaklar hafif
// geriye), kapanınca dil bir an dudak yalar, kafa yerine iner.
const YAWN_T = 2.8;
function yawnFace(t, p, k = 1) {
  const up = hump(t, 0.1, 0.8, 1.75, 2.5);
  addAngles(p, { head: -18 * up * k, neck: -5 * up * k, earN: -10 * up, earF: -6 * up });
  p.breath = Math.min(1, (p.breath ?? 0) + hump(t, 0.0, 0.7, 1.4, 2.4));
  const eyes = 1 - 0.7 * phase(t, 0.3, 0.6) - 0.3 * phase(t, 0.6, 0.8) + phase(t, 1.8, 2.3);
  p.face = { ...p.face, eyeOpen: clamp01(eyes), mouth: t > 0.62 && t < 1.72 ? 1 : 0, tongue: t > 1.85 && t < 2.08 ? 1 : 0 };
}
const sitYawnPose = (t) => micro(sitIdlePose(0), YAWN_T, yawnFace)(t);

// Pati yalama (5 sn): yakın ön pati kalkar, tabanı içe döner (yastıklar görünür); kafa iner, dört kez yalar (dil +
// kafa küçük aşağı vuruşu, gözler yarı kapalı), sonra pati yere iner. Pati hedefi ağzın hemen altında.
const LICK_T = 5;
function lickPose(t, p, { paw0, pawTo, state0, neck, head, lickA = 1.1, lickB = 3.7 }) {
  const u = phase(t, 0.15, 1.0) * (1 - phase(t, 4.0, 4.85));
  const L = p.legs.fn;
  const win = hump(t, lickA, lickA + 0.1, lickB - 0.1, lickB);
  const k = Math.max(0, Math.sin((TAU * Math.max(0, t - lickA)) / 0.65)) * win;   // yalama vuruşu 0..1
  L.paw = [lerpN(paw0[0], pawTo[0], u) - 0.5 * k, lerpN(paw0[1], pawTo[1], u) - 0.6 * k];
  L.state = u > 0.12 ? "lift" : state0;
  L.pawAng = -70 * u;
  if (L.wristAt && u > 0) L.wristAt = null;
  const look = hump(t, 0.4, 1.1, 3.8, 4.6);
  addAngles(p, { neck: neck * look + 3 * k, head: head * look + 6 * k });
  p.face = { ...p.face, eyeOpen: 1 - 0.5 * look, tongue: k > 0.35 ? 1 : 0 };
}
const sitLickPose = (t) => micro(sitIdlePose(0), LICK_T, (t2, p) =>
  lickPose(t2, p, { paw0: sit.legs.fn.paw, pawTo: [79, 75], state0: "sit", neck: 22, head: 30 }))(t);
const loafLickPose = (t) => micro(loafIdlePose(0), LICK_T, (t2, p) => {
  // loaf'ta pati göğsün altından çıkar; göğüs biraz kalkar ki pati ağza yetişsin
  const rise = hump(t2, 0.1, 0.9, 4.1, 4.9);
  p.y -= 3 * rise;
  addAngles(p, { spine: -6 * rise, chest: -4 * rise });
  lickPose(t2, p, { paw0: loaf.legs.fn.paw, pawTo: [89, 87], state0: "curl", neck: 14, head: 28 });
})(t);

// Ayakta gerinme (4,6 sn, "aşağı bakan köpek"): ön patiler sırayla öne adım atar, göğüs yere iner (kalça yukarıda,
// kuyruk dik), gözler kapanır, kısa titreme; sonra göğüs kalkar ve patiler geri adımla eski yerine döner.
const SSTR_T = 4.6;
const standStretchPose = (t) => micro(standIdlePose(0), SSTR_T, (t, p) => {
  const steps = { fn: [[0.15, 0.75], [3.55, 4.15], 15, 3], ff: [[0.45, 1.05], [3.85, 4.45], 14, 2.6] };
  for (const [leg, [go, ret, dx, lift]] of Object.entries(steps)) {
    const ug = phase(t, ...go), ur = phase(t, ...ret);
    const u = ug * (1 - ur);
    const air = Math.sin(Math.PI * clamp01((t - go[0]) / (go[1] - go[0]))) + Math.sin(Math.PI * clamp01((t - ret[0]) / (ret[1] - ret[0])));
    const s = stand.legs[leg].paw;
    const L = p.legs[leg];
    L.paw = [s[0] + dx * u, s[1] - lift * air];
    L.pawAng = 25 * air;
    L.wristAt = lerp2(stand.legs[leg].wristAt, [-5.5, -2.6], u);   // uzanınca bilek düşer
  }
  const low = hump(t, 0.9, 2.0, 2.9, 3.7);
  const shiver = 0.6 * Math.sin(TAU * t * 7) * hump(t, 2.0, 2.15, 2.6, 2.8);
  p.x += 2.5 * low;
  p.y -= 1.5 * low;
  addAngles(p, { spine: 24 * low + shiver, chest: -6 * low, neck: -14 * low, head: -10 * low, tail0: -18 * low, tail1: -6 * low, tail2: -8 * low });
  p.legX = { ...p.legX, f1: lerpN(stand.legX.f1, 5, low), f2: lerpN(stand.legX.f2, 5, low) };
  p.face = { ...p.face, eyeOpen: 1 - 0.85 * hump(t, 1.4, 1.9, 2.8, 3.3) };
})(t);

// Yatarken gerinme (4,6 sn, uyanma zincirinde): kıvrık ön patiler çözülür ve yerde öne uzanır, göğüs öne kayar,
// kafa kalkıp esner (gözler kapalı), sonra patiler geri çekilip yeniden kıvrılır.
const LSTR_T = 4.6;
const loafStretchPose = (t) => micro(loafIdlePose(0), LSTR_T, (t, p) => {
  const reach = hump(t, 0.3, 1.5, 3.4, 4.4);
  const ex = { fn: [0.3, 1.2, 3.5, 4.3, 22], ff: [0.55, 1.5, 3.3, 4.1, 20] };
  for (const [leg, [a, b, c, d, dx]] of Object.entries(ex)) {
    const u = hump(t, a, b, c, d);
    const air = Math.sin(Math.PI * clamp01((t - a) / (b - a))) + Math.sin(Math.PI * clamp01((t - c) / (d - c)));
    const L = p.legs[leg];
    L.paw = [loaf.legs[leg].paw[0] + dx * u, loaf.legs[leg].paw[1] - 2.4 * air];
    L.state = u > 0.35 ? "stand" : "curl";
    L.pawAng = u > 0.35 ? 8 * u : 0;
  }
  p.x += 3 * reach;
  p.legX = { f1: 4 * reach, f2: 4.2 * reach };
  addAngles(p, { spine: 3 * reach, neck: -10 * reach });
  yawnFace(clamp01((t - 1.2) / 2.0) * YAWN_T, p, 0.8);   // esneme gerinmenin tepesinde (kafa kalkık)
})(t);

// ---------------------------------------------------------------------------------------------
// G4: mikrolar. Etrafa bakınma (5,4 sn): kafa yukarı bakar (kulaklar öne), aşağı-öne bakar, ortaya döner, sonra omzun
// üstünden kısa bir geri bakış (yüz yönü tek karede profil→profil, `face.flip`; izleyiciye dönük kare YOK — turn K1
// gibi), sonra öne döner. Kafa yalnız boyun açısıyla yer değiştirir (ayakta geri bakışta turn K1'deki gibi kafa omza
// çekilir, boyun gömülür). Bir göz kırpma.
const LOOK_T = 5.4;
const LOOK_BACK = [3.4, 4.3];                          // geri bakış (flip) aralığı
function lookAround(t, p, { back = null, k = 1 } = {}) {
  const up = hump(t, 0.3, 0.9, 1.5, 2.0), down = hump(t, 1.6, 2.2, 2.7, 3.1);
  const bk = hump(t, 3.1, LOOK_BACK[0], LOOK_BACK[1], 4.7);
  addAngles(p, { head: (-16 * up + 14 * down) * k, neck: (-4 * up + 7 * down - 6 * bk) * k, earN: 8 * up, earF: 5 * up });
  const flip = t >= LOOK_BACK[0] && t < LOOK_BACK[1];
  p.face = { ...p.face, flip, eyeOpen: 1 - blinkCurve(t, 2.35, 0.36) };
  if (back) back(p, bk);
}
// ayakta geri bakış: kafa omzun üstüne çekilir (turn K1: x 64, boyun gömülü), gövde hafif kısalır
function standBack(p, bk) {
  if (bk <= 0) return;
  p.squash = { cx: 24, sx: 1 - 0.1 * bk, headDy: -1 * bk - 3 * bk, headTo: 64, headW: bk };
  const [nx, ny] = p.shifts.neck || [0, 0];
  p.shifts.neck = [nx - 4 * bk, ny + 3 * bk];
}
const standLookPose = (t) => micro(standIdlePose(0), LOOK_T, (t, p) => lookAround(t, p, { back: standBack }))(t);
const sitLookPose = (t) => micro(sitIdlePose(0), LOOK_T, (t, p) => lookAround(t, p))(t);
const loafLookPose = (t) => micro(loafIdlePose(0), LOOK_T, (t, p) => lookAround(t, p, { k: 0.8 }))(t);

// Kuyruk sallama (3,6 sn): kuyruğun uç yarısı kalkıp üç kez sağa-sola vurur (biraz huzursuz / dikkat), sonra yerine
// yavaşça yatışır. Kök sabit; genlik uca doğru artar.
const SWISH_T = 3.6;
function tailSwish(t, p, amp = 1) {
  const env = hump(t, 0.1, 0.5, 2.6, 3.5);
  const w = Math.sin((TAU * Math.max(0, t - 0.25)) / 0.75);
  const lift = hump(t, 0.05, 0.45, 2.8, 3.5);
  addAngles(p, { tail2: (6 * w - 6 * lift) * env * amp, tail3: (12 * w - 8 * lift) * env * amp, tail4: 18 * w * env * amp, tail5: 22 * w * env * amp });
}
const sitSwishPose = (t) => micro(sitIdlePose(0), SWISH_T, (t, p) => tailSwish(t, p))(t);
const loafSwishPose = (t) => micro(loafIdlePose(0), SWISH_T, (t, p) => tailSwish(t, p, 0.8))(t);
const standSwishPose = (t) => micro(standIdlePose(0), SWISH_T, (t, p) => tailSwish(t, p, -1))(t);

// ---------------------------------------------------------------------------------------------
// wall_scratch (9,5 sn): ekran kenarına (duvara) dönük tırnak törpüleme. Kedi arka patilerle bir adım öne gelir ve arka
// ayakları üstüne kalkar (omurga −60°, kuyruk yerde arkaya uzanır), ön patiler duvara uzanır (pati tabanı duvara dönük),
// patiler sırayla yukarıdan aşağı çeker (6 vuruş, gövde her vuruşta hafif yaylanır, gözler kısık), sonra aynı yoldan
// iner ve geri adımla ayakta duruşa döner. Duvar çizgisi kare x ≈ WALL_X (ayakta burun ucu x 98) — uygulama pencereyi
// buna göre kenara dayar. Uçlar birebir `stand_idle` ilk karesi.
export const WALL_X = 98;
const WS_T = 9.5, WS_UP = [0.2, 2.6], WS_DOWN = [6.9, 9.3];
const WS_STROKE = 0.72;                                           // bir patinin bir vuruş süresi (çekiş + dönüş)
const WS_TOP = 28, WS_BOT = 46;                                   // vuruşun pati y aralığı
const REAR = (() => {
  const p = standIdlePose(0);
  p.x = 50; p.y = 86;
  Object.assign(p.angles, { spine: -60, chest: 0, neck: 85, head: -15, tail0: 100, tail1: 15, tail2: 20, tail3: 15, tail4: 10, tail5: 5 });
  p.legs.fn = { paw: [WALL_X - 2, WS_TOP + 4], state: "stand", pawAng: -80, wristAt: [-2.8, -3.2] };
  p.legs.ff = { paw: [WALL_X - 3, WS_TOP + 12], state: "stand", pawAng: -80, wristAt: [-2.8, -3.2] };
  p.legs.hn = { paw: [42, G], hock: 35, state: "stand" };
  p.legs.hf = { paw: [48, G - 1], hock: 35, state: "stand" };
  p.legX = { ...p.legX, f1: 5, f2: 5 };
  return p;
})();
/** Patinin vuruş konumu: s 0..1 (0–0,6 duvarda aşağı çekiş, 0,6–1 duvardan hafif ayrılıp yukarı dönüş). */
function strokePaw(s, x) {
  if (s < 0.6) return [x, lerpN(WS_TOP, WS_BOT, easeInOut(s / 0.6))];
  const u = (s - 0.6) / 0.4;
  return [x - 3 * Math.sin(Math.PI * u), lerpN(WS_BOT, WS_TOP, easeInOut(u))];
}
function wallScratchPose(t) {
  const s0 = standIdlePose(0);
  if (t <= 0 || t >= WS_T) return s0;
  const up = phase(t, ...WS_UP) * (1 - phase(t, ...WS_DOWN));
  const p = lerpPose(s0, REAR, up, linear);
  // arka patiler: tek tek adım (yalnız kalkıkken yer değiştirir)
  for (const [leg, go, back] of [["hn", [0.2, 0.8], [8.75, 9.35]], ["hf", [0.6, 1.2], [8.35, 8.95]]]) {
    const u = phase(t, ...go) * (1 - phase(t, ...back));
    const arc = (w) => Math.sin(Math.PI * clamp01((t - w[0]) / (w[1] - w[0])));
    const s = s0.legs[leg].paw, r = REAR.legs[leg].paw;
    p.legs[leg].paw = [lerpN(s[0], r[0], u), lerpN(s[1], r[1], u) - 3 * (arc(go) + arc(back))];
  }
  // ön patiler: kalkışta yerden duvara yay çizerek, vuruşlarda sırayla aşağı çekiş
  const scr = hump(t, WS_UP[1] - 0.1, WS_UP[1] + 0.2, WS_DOWN[0] - 0.2, WS_DOWN[0] + 0.1);
  for (const [leg, off] of [["fn", 0], ["ff", 0.5]]) {
    const base = REAR.legs[leg].paw;
    const s = (((t - WS_UP[1]) / WS_STROKE + off) % 1 + 1) % 1;
    const st = strokePaw(s, base[0]);
    const L = p.legs[leg];
    L.paw = lerp2(L.paw, st, scr);
    L.paw[0] = Math.min(L.paw[0], WALL_X - 1);                    // pati duvarı geçmez
  }
  // her vuruşta gövde hafif yaylanır; gözler kısılır, kulaklar hafif geride
  const bob = Math.sin((TAU * (t - WS_UP[1])) / WS_STROKE) * scr;
  p.y += 0.8 * bob;
  addAngles(p, { spine: 2 * bob, earN: -6 * scr, earF: -6 * scr });
  p.face = { ...p.face, eyeOpen: 1 - 0.55 * scr };
  return p;
}

// ---------------------------------------------------------------------------------------------
// G6a: avlanma. Fark etme → sinsice yürüme (stalk: alçak, yavaş) → çömelme (crouch) → popo sallama → atılma (pounce)
// → konma (LAND) → sonuç: yakaladı (patilerle iki kez bastırır, kalkıp oturur) / kaçırdı (patileri kaldırıp altına
// bakar, oturur). Uçlar boşta pozlara bağlanır (stand_idle başı, sit_idle sonu); stalk ve crouch kendi döngüleri, ilk
// kareleri geçişlerin bağlandığı poz. Yerdeki pati ekranda sabit (pencere dx kadar ilerlerken karede dx kadar geri).
export const HUNT_TAIL_ROOT = [0, 2];
const HUNT_TAIL = { tail0: 95, tail1: 10, tail2: 10, tail3: 10, tail4: 10, tail5: 10 };
function lowPose(dy, neck, head, spine = 0) {
  const p = standIdlePose(0);
  p.y += dy;
  Object.assign(p.angles, { spine, neck: p.angles.neck + neck, head, earN: 6, earF: 6, ...HUNT_TAIL });
  // Kuyruk aşağı sarkarken kökü sağrının içine iner: ayaktaki dik kuyruk için yükseltilmiş kök (−5,5) burada sağrının
  // üstünde ayrı bir yumru + çentik bırakıyordu (kullanıcı geri bildirimi, G6a).
  p.shifts.tail0 = [...HUNT_TAIL_ROOT];
  return p;
}
/** a → b: gövde [b0, b1] aralığında, patiler kendi adım aralıklarında kalkıp taşınır (yalnız kalkıkken yer değiştirir). */
function moveBetween(t, a, b, [b0, b1], steps = {}) {
  const p = lerpPose(a, b, phase(t, b0, b1), linear);
  for (const [leg, [t0, t1, lift]] of Object.entries(steps)) {
    const u = phase(t, t0, t1);
    p.legs[leg].paw = stepPaw(a.legs[leg].paw, b.legs[leg].paw, u, lift);
  }
  return p;
}
export const STALK = { N: 16, dx: 1, stance: 12, dy: 7,
  legs: { hn: [0, 22.3, G, 1.6], fn: [4, 75.4, G, 2.0], hf: [8, 27.8, G - 1, 1.4], ff: [12, 72.5, G - 1, 1.6] } };
const STALK_BASE = lowPose(STALK.dy, 45, 5);
function stalkPose(f) {
  const { N, dx, stance, legs } = STALK, reach = stance * dx;
  const p = structuredClone(STALK_BASE);
  for (const [leg, [off, x0, gy, lift]] of Object.entries(legs)) {
    const k = (((f - off) % N) + N) % N, L = p.legs[leg], hind = leg[0] === "h";
    const back = x0 - reach / 2, front = x0 + reach / 2;
    if (k <= stance) {
      L.paw = [front - dx * k, gy]; L.onGround = true; L.pawAng = 0;
      if (hind) L.hock = 20 + 10 * (k / stance);
    } else {
      const u = (k - stance) / (N - stance), s = Math.sin(Math.PI * u);
      L.paw = [back + (front - back) * easeInOut(u), gy - lift * s]; L.onGround = false;
      if (hind) { L.hock = 30 - 10 * u + 10 * s; L.pawAng = 20 * s; } else L.pawAng = 30 * s;
    }
  }
  const ph = (TAU * f) / N;
  p.y += 0.3 * Math.sin(2 * ph);              // gövde neredeyse hiç yaylanmaz
  p.angles.neck -= 1.5 * Math.sin(2 * ph);    // kafa sabit kalır (gözler avda)
  p.angles.tail5 += 6 * Math.sin(ph);         // kuyruk ucu ağır kıpırtı
  return p;
}
const CROUCH = (() => {
  const p = lowPose(13, 50, 8, 4);
  p.legs.hn = { ...p.legs.hn, paw: [30, G], hock: 50 };
  p.legs.hf = { ...p.legs.hf, paw: [35, G - 1], hock: 50 };
  p.legs.fn = { ...p.legs.fn, paw: [74, G] };
  p.legs.ff = { ...p.legs.ff, paw: [69, G - 1] };
  return p;
})();
const CROUCH_T = 4;
function crouchPose(t) {
  const p = structuredClone(CROUCH);
  p.breath = 0.5 - 0.5 * Math.cos((TAU * t) / 2);          // heyecanlı, hızlı nefes
  p.angles.tail5 += 10 * Math.sin((TAU * t) / 2);          // kuyruk ucu seğirir
  p.angles.tail4 += 4 * Math.sin((TAU * t) / 2 - 0.6) + 4 * Math.sin(0.6);
  return p;
}
const S2STK_T = 2.4;
function standToStalkPose(t) {
  const a = standIdlePose(0), b = stalkPose(0);
  if (t <= 0) return a;
  if (t >= S2STK_T) return b;
  const p = moveBetween(t, a, b, [0.5, 2.3], { hn: [0.8, 1.3, 2], hf: [1.1, 1.6, 2], fn: [1.4, 1.85, 2], ff: [1.7, 2.15, 2] });
  const n = hump(t, 0, 0.3, 0.7, 1.3);                        // fark etme: kafa kalkar, donar
  addAngles(p, { neck: -6 * n, head: -4 * n });
  p.angles.earN = p.angles.earF = 6 * phase(t, 0, 0.3);      // kulaklar hemen öne
  return p;
}
const STK2C_T = 1;
function stalkToCrouchPose(t) {
  const a = stalkPose(0), b = CROUCH;
  if (t <= 0) return a;
  if (t >= STK2C_T) return structuredClone(b);
  return moveBetween(t, a, b, [0, 1], { hf: [0, 0.45, 1.5], hn: [0.2, 0.55, 1], fn: [0.35, 0.7, 1.5], ff: [0.55, 0.9, 1.5] });
}
// Popo sallama (2,6 sn, 15 fps): kafa ve göğüs yerde sabit, gözler ileride; sağrı crouch'tan WIG.rise px kalkar.
// 0,15–1,4 sn giderek artan sallanma (WIG.hz): arka patiler sırayla kalkıp basar (en belirgin işaret), kalça ileri-geri
// sallanır, yakın/uzak uyluk yer değiştirir ve uyluk genişliği değişir (yana salınım yanılsaması), omurgada omuzdan
// kuyruk köküne giden S dalgası, kuyruk alçakta S kıvrımlı, ucu ters fazda seğirir. 1,9–2,15 sağrı crouch'a çöker,
// 2,15–2,6 tam donma (crouch karesi) → pounce.
export const WIG = { T: 2.6, hz: 2.5, rise: 4, build: [0.15, 1.4], settle: [1.9, 2.15] };
const WIG_T = WIG.T;
const CHEST_L = 26 + (CROUCH.shifts.chest?.[0] ?? 0);   // kalçadan göğüs eklemine uzaklık
/** Kalça (p.x/y) oynarken göğüs eklemini base'deki yerinde ve yönünde tutar (omurga açısı + uzunluk düzeltilir). */
function pinChest(p, base) {
  const s0 = ((base.angles.spine + (base.rot || 0)) * Math.PI) / 180;
  const C = [base.x + CHEST_L * Math.cos(s0), base.y + CHEST_L * Math.sin(s0)];
  const s1 = Math.atan2(C[1] - p.y, C[0] - p.x), len = Math.hypot(C[0] - p.x, C[1] - p.y);
  const dA = ((s1 - s0) * 180) / Math.PI;
  p.angles.spine += dA; p.angles.chest -= dA;
  p.shifts.chest = [(p.shifts.chest?.[0] ?? 0) + len - CHEST_L, p.shifts.chest?.[1] ?? 0];
}
function crouchWigglePose(t) {
  const p = structuredClone(CROUCH);
  if (t <= 0 || t >= WIG.settle[1]) return p;                      // başta ve donmada birebir crouch
  const rise = hump(t, 0.05, 0.45, WIG.settle[0], WIG.settle[1]);
  const k = easeInOut(phase(t, ...WIG.build)) * (1 - phase(t, WIG.settle[0], WIG.settle[1]));
  const w = TAU * WIG.hz * (t - WIG.build[0]), sw = Math.sin(w), cw = Math.cos(w);
  // sağrı: kalkar, ileri-geri ve hafif yukarı-aşağı sallanır
  p.y -= WIG.rise * rise + 1.2 * k * Math.sin(2 * w);
  p.x += 3.2 * k * sw;
  pinChest(p, CROUCH);
  // omurgada S dalgası: göğüs kalçadan sonra gelir; boyun telafi eder → kafa yerinde
  const chestWave = 3.5 * k * Math.sin(w - 1.2);
  addAngles(p, { chest: chestWave, neck: -chestWave });
  // arka patiler sırayla: kalkan pati biraz öne basar
  const lift = (u) => Math.max(0, u);
  p.legs.hn.paw = [p.legs.hn.paw[0] + 0.8 * k * lift(sw), p.legs.hn.paw[1] - 3 * k * lift(sw)];
  p.legs.hf.paw = [p.legs.hf.paw[0] + 0.8 * k * lift(-sw), p.legs.hf.paw[1] - 3 * k * lift(-sw)];
  p.legs.hn.onGround = lift(sw) * k < 0.2; p.legs.hf.onGround = lift(-sw) * k < 0.2;
  // yana salınım yanılsaması: uyluklar ters fazda kayar (örtüşme yer değiştirir), uyluk genişliği değişir
  const hn = p.shifts.hip_n ?? [0, 0], hf = p.shifts.hip_f ?? [0, 0];
  p.shifts.hip_n = [hn[0] + 2 * k * sw, hn[1]];
  p.shifts.hip_f = [hf[0] - 2 * k * sw, hf[1]];
  p.thigh = (p.thigh ?? 1) * (1 + 0.1 * k * cw);
  // kuyruk: alçakta S kıvrımı, dalga uca doğru gecikerek ilerler, uç ters fazda
  const sc = rise;
  addAngles(p, { tail1: -8 * sc, tail2: -6 * sc, tail3: 6 * sc, tail4: -10 * sc, tail5: -18 * sc }); // öne kıvrık S, uç kare içinde
  ["tail2", "tail3", "tail4", "tail5"].forEach((b, i) => { p.angles[b] += (3 + 3 * i) * k * Math.sin(w - Math.PI - 0.7 * i); });
  return p;
}
// Atılma ve sonuçlar "dünya" konumunda kurulur (x, atılmanın başındaki pencereye göre), kare pozu = dünya pozu − pencere
// kayması. Pencere tam sayı px ilerler; yerdeki pati dünyada sabit olduğu için ekranda kaymaz.
function shiftPose(p, s) {
  p.x += s;
  for (const L of Object.values(p.legs)) L.paw = [L.paw[0] + s, L.paw[1]];
  return p;
}
/** Dünya pozlu animasyon: win(t) pencere kayması (tam sayı px); kare i'den sonra pencere win(t[i+1]) − win(t[i]) ilerler. */
function worldAnim(name, T, fps, world, win, first, last) {
  const n = Math.max(1, Math.round(T * fps)), at = (i) => (i / n) * T;   // procFrames'in kare zamanları
  return procFrames({ name, loop: false, duration: T, fps, dx: (i) => win(at(i + 1)) - win(at(i)),
    fn: (t) => (t <= 0 ? structuredClone(first) : t >= T ? structuredClone(last) : shiftPose(world(t), -win(t))) });
}
// LAND: konma pozu — ön patiler önde yere bastırılmış, göğüs alçak, sağrı yukarıda, kuyruk arkada alçak (karede kalır).
export const LAND = (() => {
  const p = lowPose(8, 55, 30, 14);
  p.x = 38;
  Object.assign(p.angles, { tail0: 105, tail1: 12, tail2: 12, tail3: 12, tail4: 10, tail5: 8 });
  p.legs.fn = { ...p.legs.fn, paw: [88, G] };
  p.legs.ff = { ...p.legs.ff, paw: [84, G - 1] };
  p.legs.hn = { ...p.legs.hn, paw: [36, G], hock: 30 };
  p.legs.hf = { ...p.legs.hf, paw: [41, G - 1], hock: 30 };
  return p;
})();
// pounce (1,4 sn, 15 fps): yüklenme 0–0,25 · itme 0,25–0,45 (arka patiler yerde) · uçuş 0,45–0,78 (pencere POUNCE.D px
// ilerler) · konma 0,78–0,95 (ön patiler yerde) · oturma 0,95–1,4. Son kare LAND.
export const POUNCE = { T: 1.4, fps: 15, D: 36, fly: [0.45, 0.78] };
const pounceWin = (t) => Math.round(POUNCE.D * clamp01((t - POUNCE.fly[0]) / (POUNCE.fly[1] - POUNCE.fly[0])));
const POUNCE_KEYS = (() => {
  const D = POUNCE.D, c = CROUCH;
  const load = structuredClone(c);
  load.y += 1.5; addAngles(load, { spine: -3, tail5: 20, tail4: 8 });
  const ext = structuredClone(c);
  ext.x += 8; ext.y -= 6;
  addAngles(ext, { spine: -22, neck: -12, earN: 2, earF: 2 });
  ext.legs.hn.hock = ext.legs.hf.hock = 10;
  ext.legs.fn = { ...ext.legs.fn, paw: [88, 96], onGround: false, pawAng: 30 };
  ext.legs.ff = { ...ext.legs.ff, paw: [84, 98], onGround: false, pawAng: 30 };
  const air = structuredClone(c);
  air.x += 26; air.y -= 16;
  Object.assign(air.angles, { spine: -4, head: 5, earN: -8, earF: -8, tail0: 120, tail1: 3, tail2: 3, tail3: 3, tail4: 2, tail5: 2 });
  air.angles.neck = c.angles.neck - 10;
  air.legs.fn = { ...air.legs.fn, paw: [113, 90], onGround: false, pawAng: 10 };
  air.legs.ff = { ...air.legs.ff, paw: [109, 92], onGround: false, pawAng: 10 };
  air.legs.hn = { ...air.legs.hn, paw: [29, 98], onGround: false, hock: 8, pawAng: 30 };
  air.legs.hf = { ...air.legs.hf, paw: [33, 99], onGround: false, hock: 8, pawAng: 30 };
  const touch = shiftPose(structuredClone(LAND), D);
  touch.y -= 5; addAngles(touch, { spine: 10, tail0: -10 });
  touch.legs.hn = { ...touch.legs.hn, paw: [24 + D, 100], onGround: false };
  touch.legs.hf = { ...touch.legs.hf, paw: [28 + D, 101], onGround: false };
  const land = shiftPose(structuredClone(LAND), D);
  return [{ t: 0, pose: c }, { t: 0.25, pose: load }, { t: 0.45, pose: ext }, { t: 0.6, pose: air, ease: linear },
    { t: 0.78, pose: touch, ease: linear }, { t: 0.95, pose: land }, { t: POUNCE.T, pose: land }];
})();
function pounceWorld(t) {
  const p = sampleAnimation(POUNCE_KEYS, t);
  p.y += 1.5 * hump(t, 0.95, 1.05, 1.1, 1.35);              // konunca hafif çöküp toparlanır
  return p;
}
// Sonuçlar (10 fps): LAND'den sit_idle'a. Kedi oturmak için arka patilerini öne toplar; pencere RES_S px ilerler (ön
// patiler neredeyse yerinde kalır). Kuyruk havadan geriye-aşağı süpürülüp öne dolanır (stand_to_sit gibi).
const RES_S = 20;
function landToSit(t, t0, T = 2) {
  // kuyruk 105 → 4: aşağıdan öne dolanır (açı azalırken gövdenin altından geçer)
  const sitW = shiftPose(sitIdlePose(0), RES_S);
  const w = (a, b) => [t0 + a * T, t0 + b * T];
  const body = phase(t, ...w(0.05, 0.95));
  const p = lerpPose(LAND, sitW, body, linear);
  const steps = { hn: [0, 0.45, 4], hf: [0.2, 0.65, 3.5], fn: [0.6, 0.8, 1.5], ff: [0.7, 0.9, 1.5] };
  for (const [leg, [a, b, lift]] of Object.entries(steps)) {
    const u = phase(t, ...w(a, b)), L = p.legs[leg];
    L.paw = stepPaw(LAND.legs[leg].paw, sitW.legs[leg].paw, u, lift);
    L.state = u < 0.5 ? LAND.legs[leg].state : sitW.legs[leg].state;
    if (leg[0] === "f") L.wristAt = lerp2(LAND.legs[leg].wristAt, SIT_WRIST, body);
  }
  const tl = phase(t, ...w(0.3, 1));
  for (const k of ["tail0", "tail1", "tail2", "tail3", "tail4", "tail5"]) p.angles[k] = lerpN(LAND.angles[k], sitW.angles[k], tl);
  const curl = Math.sin(Math.PI * tl);
  for (const [k, a] of [["tail1", 16], ["tail2", 34], ["tail3", 40], ["tail4", 30], ["tail5", 18]]) p.angles[k] += a * curl;
  for (const k of ["tail0", "tail1", "tail2", "tail3", "tail4", "tail5"])
    p.shifts[k] = [0, 1].map((i) => lerpN(LAND.shifts[k]?.[i] ?? 0, sitW.shifts[k]?.[i] ?? 0, tl));
  p.tailFront = tl > 0.8;
  return p;
}
const resWin = (t0, T = 2) => (t) => Math.round(RES_S * phase(t, t0 + 0.05 * T, t0 + 0.95 * T));
// Yakaladı (3,8 sn): patilerle iki kez bastırır (göğüs iner, kafa aşağı bakar), sonra kalkıp gururla oturur.
const CAUGHT = { T: 3.8, sit: 1.6 };
function caughtWorld(t) {
  const p = landToSit(t, CAUGHT.sit);
  const press = hump(t, 0.2, 0.45, 0.5, 0.75) + hump(t, 0.85, 1.1, 1.15, 1.4);
  p.y += 1.5 * press;
  addAngles(p, { spine: 7 * press, neck: 4 * press, head: 10 * press });
  const proud = hump(t, 1.6, 2.2, 3.2, 3.8);                  // çene yukarıda, gözler memnun kısık
  addAngles(p, { neck: -8 * proud, head: -6 * proud });
  p.face = { ...p.face, eyeOpen: 1 - 0.35 * proud };
  return p;
}
// Kaçırdı (4,2 sn): ön patileri kaldırıp altına bakar (boş), şaşkın kafa kaldırır, kulak kıpırdar, sonra oturur.
const MISSED = { T: 4.2, sit: 2 };
function missedWorld(t) {
  const p = landToSit(t, MISSED.sit);
  const peek = hump(t, 0.2, 0.6, 1.1, 1.5);
  p.legs.fn.paw = [p.legs.fn.paw[0] - 3 * peek, p.legs.fn.paw[1] - 5 * peek];
  p.legs.ff.paw = [p.legs.ff.paw[0] - 2 * peek, p.legs.ff.paw[1] - 3 * peek];
  p.legs.fn.pawAng = 25 * peek; p.legs.ff.pawAng = 20 * peek;
  addAngles(p, { neck: 6 * peek, head: 22 * peek });
  const huh = hump(t, 1.5, 1.8, 2.2, 2.6);
  addAngles(p, { head: -12 * huh, earN: -10 * huh, earF: 4 * huh });
  return p;
}
// ---------------------------------------------------------------------------------------------
// ---------------------------------------------------------------------------------------------
// G6b: koşu (dörtnal). Ayak sırası: uzak arka → yakın arka → uzak ön → yakın ön; son karede dört pati havada
// (toplanmış uçuş: arka patiler gövdenin altına gelir). Yerdeki pati karede tam dx kadar geri gider (ekranda sabit).
export const RUN = { N: 10, fps: 15, dx: 4, stance: 3, dy: -1,
  // bacak: [faz (kare), basma alanının ortası x, zemin y, salınım yüksekliği]
  legs: { hf: [0, 30, G - 1, 6], hn: [1, 26, G, 6.5], ff: [4, 76, G - 1, 7], fn: [5, 80, G, 7.5] } };
const RUN_Y = [0.5, 1, 1, 0.5, 0, 1, 1, 0.5, -0.5, -1.5];      // gövde yaylanması (basışta iner, uçuşta kalkar)
const RUN_SP = [-3, -3, -2, 0, 2, 3, 3, 2, 0, -2];             // gövde eğimi: arka basınca göğüs kalkar, ön basınca iner
const RUN_BASE = (() => {
  const p = standIdlePose(0);
  p.y += RUN.dy;
  addAngles(p, { neck: 12, head: 10 });
  Object.assign(p.angles, { earN: -6, earF: -6, tail0: -110, tail1: 4, tail2: 8, tail3: 12, tail4: 16, tail5: 20 });
  return p;
})();
/** φ: döngü içindeki konum (kare cinsinden, 0..N); lift: zıplamada gövde ek yüksekliği (px). */
function runPose(phi, lift = 0) {
  const { N, dx, stance, legs } = RUN, reach = stance * dx;
  const p = structuredClone(RUN_BASE);
  for (const [leg, [off, x0, gy, up]] of Object.entries(legs)) {
    const k = (((phi - off) % N) + N) % N, L = p.legs[leg], hind = leg[0] === "h";
    const back = x0 - reach / 2, front = x0 + reach / 2;
    if (k <= stance) {
      L.paw = [front - dx * k, gy]; L.onGround = true; L.pawAng = 0;
      if (hind) L.hock = 10 + 20 * (k / stance);
    } else {
      const u = (k - stance) / (N - stance), s = Math.sin(Math.PI * u);
      const ux = hind ? easeInOut(u) : 1 - (1 - u) ** 2;      // ön pati öne erken uzanır
      L.paw = [back + (front - back) * ux, gy - up * s - lift]; L.onGround = false;
      if (hind) { L.hock = 30 - 20 * u + 25 * s; L.pawAng = 35 * s; } else L.pawAng = 70 * s;
    }
  }
  const i = Math.floor(phi) % N, j = (i + 1) % N, w = phi - Math.floor(phi);
  p.y += RUN_Y[i] + (RUN_Y[j] - RUN_Y[i]) * w - lift;
  p.angles.spine += RUN_SP[i] + (RUN_SP[j] - RUN_SP[i]) * w;
  const ph = (TAU * phi) / N;
  p.angles.neck -= 2 * Math.sin(ph + 1);                       // kafa sabit kalmaya çalışır
  p.angles.tail3 += 3 * Math.sin(ph - 0.6);
  p.angles.tail5 += 6 * Math.sin(ph - 1.2);
  return p;
}
const runFrames = (name, n, phiOf, liftOf = () => 0) => ({ name, view: "side", loop: true,
  frames: Array.from({ length: n }, (_, f) => ({ pose: runPose(phiOf(f), liftOf(f)), ms: Math.round(1000 / RUN.fps),
    ax: GROUND_POINT[0], ay: GROUND_POINT[1], dx: RUN.dx })) });
// Zıplamalı koşu (run çeşidi): bir döngü, uçuş (son kare) 5 kareye uzar, gövde 5 px kalkar. İlk kare run'ın ilk karesi.
export const HOP = { N: 14, at: 9, len: 5, h: 5 };
const hopPhi = (f) => (f <= HOP.at ? f : HOP.at + (f - HOP.at) / HOP.len);
const hopLift = (f) => (f <= HOP.at ? 0 : HOP.h * Math.sin((Math.PI * (f - HOP.at)) / HOP.len));

/**
 * Dünyada adım planlı geçiş (a → b, n kare): pencere DX[i] kadar ilerler; her pati yalnız kendi adım aralıklarında
 * ([kare0, kare1, yay]) kalkar, adımlar arasında dünyada sabit (ekranda kaymaz). Gövde body(u) ile a'dan b'ye.
 */
function steppedTransition(a, b, n, DX, steps, body = easeInOut) {
  const W = DX.reduce((acc, d, i) => (acc.push(acc[i] + d), acc), [0]);
  return (i) => {
    if (i <= 0) return structuredClone(a);
    if (i >= n) return structuredClone(b);
    const p = lerpPose(a, b, body(i / n), linear);
    for (const [leg, ss] of Object.entries(steps)) {
      const A = a.legs[leg].paw, B = [b.legs[leg].paw[0] + W[n], b.legs[leg].paw[1]], gy = leg.endsWith("n") ? G : G - 1;
      // adım uçları: son adım b'de biter; aradakiler, patinin yerde kalacağı yolun (sonraki kalkışa kadarki pencere
      // kayması d) ortası gövdenin altına gelecek yere basar: rest + d/2 (rest = o andaki gövdeye göre pati yeri)
      const pts = ss.map(([, i1], k) => {
        if (k === ss.length - 1) return B;
        const rest = A[0] + (b.legs[leg].paw[0] - A[0]) * body(i1 / n), d = W[ss[k + 1][0]] - W[i1];
        return [rest + d / 2 + W[i1], gy];
      });
      let pos = A, air = 0, ground = a.legs[leg].onGround !== false;
      for (const [k, [i0, i1, lift]] of ss.entries()) {
        const from = k ? pts[k - 1] : A;
        if (i < i0) { pos = from; ground = k ? true : a.legs[leg].onGround !== false; break; }
        const u = clamp01((i - i0) / (i1 - i0));
        pos = stepPaw(from, pts[k], easeInOut(u), lift);
        air = Math.sin(Math.PI * u); ground = u >= 1 && pts[k][1] >= gy;
        if (u < 1) break;
      }
      const L = p.legs[leg];
      L.paw = [pos[0] - W[i], pos[1]];
      L.onGround = ground;
      if (leg[0] === "h") { L.hock += 18 * air; L.pawAng = Math.max(L.pawAng ?? 0, 30 * air); }
      else L.pawAng = Math.max(L.pawAng ?? 0, 55 * air);
    }
    return p;
  };
}
// yürümeden koşuya: 1 sn (15 kare), pencere 2 → 4 px/kare hızlanır; son adımlar dörtnalın sırasına girer
const W2R_N = 15, W2R_DX = [2, 2, 2, 2, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4];
const W2R_STEPS = { fn: [[0, 3, 2], [6, 10, 4], [13, 15, 5]], ff: [[2, 6, 3], [12, 15, 5]],
  hn: [[1, 5, 3], [9, 15, 5]], hf: [[3, 7, 3], [8, 15, 5]] };
const w2r = steppedTransition(walkPose(0), runPose(0), W2R_N, W2R_DX, W2R_STEPS);
// koşudan yürümeye: 1,2 sn (18 kare), 4 → 2 px/kare yavaşlar
const R2W_N = 18, R2W_DX = [4, 4, 4, 4, 4, 3, 3, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2, 2];
const R2W_STEPS = { hn: [[0, 1, 2], [4, 8, 4], [13, 17, 3]], ff: [[0, 4, 4], [9, 13, 3]], fn: [[0, 5, 4], [14, 18, 3]],
  hf: [[2, 7, 4], [11, 15, 3]] };
const r2w = steppedTransition(runPose(0), walkPose(0), R2W_N, R2W_DX, R2W_STEPS);

// ---------------------------------------------------------------------------------------------
// G6c: loaf'ta kafa izleme (yalnız izleme; gövde loaf_idle'ın ilk karesinde kalır). Zaman değil YÖN çizelgesi:
// kare i = taraf × 5 + yükseklik. Taraf 0 = imleç önde (kafa ileri), 1 = imleç arkada (kafa omzun üstünden geri, aynalı).
// Yükseklik 0..4 = imleç kedinin göz hizasında → çok yukarıda (kafa her basamakta 7° kalkar). Kare 0 = loaf_idle'ın
// ilk karesi. Uygulama hedef kareye komşu kareler üzerinden (100 ms'de bir basamak) yürür; taraf değişirken önce
// yükseklik 0'a iner, aynalanma 0 ↔ 5 arasında olur.
export const TRACK = { levels: 5, step: 7 };
function loafTrackPose(i) {
  const p = loafIdlePose(0);
  const back = i >= TRACK.levels, h = i % TRACK.levels, up = TRACK.step * h;
  if (!h && !back) return p;
  // ileri bakışta kafa yukarı = eksi açı; aynalı (geri) kafada yukarı = artı açı
  addAngles(p, { head: back ? up : -up, neck: -1.5 * h - (back ? 6 : 0), earN: 1.5 * h, earF: 1 * h });
  if (back) p.face = { ...p.face, flip: true };
  return p;
}

// Oturarak boşta: 12 sn döngü. Nefes 4 sn'de bir (1 px), kuyruk ucu tek yavaş salınım, bir kez kısa kulak kıpırtısı.
function sitIdlePose(t) {
  const breath = 0.5 - 0.5 * Math.cos((TAU * t) / 4);
  const w = Math.sin((TAU * t) / 12);
  return withAngles(sit, { tail3: 2 * w, tail4: 6 * w, tail5: 8 * Math.sin((TAU * t) / 12 - 0.6) + 8 * Math.sin(0.6), ...earTwitch(t, 7.4, 0.8) }, { breath });
}

// ---------------------------------------------------------------------------------------------
// Uyku grubu. Nefes belirgin (pozlarda breathAmp 2 → göğüs/sırt 1–2 px), ~3,4–3,8 sn; kuyruk ucu çok yavaş.
// Pozisyon değiştirmeler yavaş (3,2 sn, çok yumuşak başla/bitir), gözler kapalı. Mikrolar uyku döngüsünün ilk
// karesiyle başlar ve biter.
const sleepLoop = (base, period, cycles, tailKey = "tail5", tailAmp = 3) => (t) => {
  const breath = 0.5 - 0.5 * Math.cos((TAU * t) / period);
  const w = Math.sin((TAU * t) / (period * cycles));
  return withAngles(base, { [tailKey]: tailAmp * w }, { breath });
};
const sleepPose = sleepLoop(sleep, 3.6, 3);
const curlPose = sleepLoop(sleepCurl, 3.8, 3, "tail5", 2);
const sidePose = sleepLoop(sleepSide, 3.4, 3, "tail4", 3);

/** İki poz arasında yavaş geçiş (tek seferlik): ilk kare a, son kare b (birebir). */
const transition = (name, a, b, seconds = 3.2) => () =>
  sampleFrames({ name, loop: false, fps: 10, keys: [{ t: 0, pose: a }, { t: seconds, pose: b, ease: easeInOutSoft }] });

/**
 * Kafa geriye kıvrılırken (aynalı kafaya geçiş): kafa önce izleyiciye döner (view 1), dönükken ayna değişir
 * (önden yüz simetrik olduğu için görünmez), sonra yan profile iner. ilk kare a, son kare b (birebir).
 */
const turnTransition = (name, a, b, seconds = 3.6) => () => {
  const mid = (flip) => {
    const m = lerpPose(a, b, 0.5, linear);
    m.face = { ...m.face, view: 1, eyeOpen: 0, flip };
    return m;
  };
  const t1 = seconds * 0.5;
  return sampleFrames({
    name, loop: false, fps: 10,
    keys: [
      { t: 0, pose: a },
      { t: t1, pose: mid(!!a.face?.flip), ease: easeInOut },
      { t: t1 + 0.01, pose: mid(!!b.face?.flip), ease: linear },
      { t: seconds, pose: b, ease: easeInOut },
    ],
  });
};

// Uykuda seğirme: kulak fiskesi + ön pati kıpırtısı (1,8 sn).
function twitchPose(t) {
  const p = flick(t, 0.9, 0.12, 0.45);
  const q = withAngles(sleep, earTwitch(t, 0.25, 0.9));
  q.legs.fn.paw = [q.legs.fn.paw[0] + 1.2 * p, q.legs.fn.paw[1] - 1.5 * p];
  q.legs.fn.pawAng = (q.legs.fn.pawAng || 0) + 18 * p;
  return q;
}
// Oturarak kulak kıpırtısı (mikro, 1,6 sn): çift seğirme + kafa eğmesi; sit_idle'ın ilk karesiyle başlar/biter.
const sitEarTwitchPose = (t) => withAngles(sit, earTwitch(t, 0.3));

// Derin iç çekiş: 1,4 sn derin nefes al (göğüs belirgin kalkar), kısa tut, 1,6 sn yavaşça ver; kafa hafif kalkar.
function sighPose(t) {
  const up = t < 1.4 ? easeInOut(t / 1.4) : t < 1.8 ? 1 : 1 - easeInOut(Math.min(1, (t - 1.8) / 1.6));
  return withAngles(sleep, { head: -5 * up, neck: -3 * up }, { breath: 1.7 * up });
}


// ---------------------------------------------------------------------------------------------
// Adım 9 B — mama/su kabında (sözleşme eki-4). Kap kedinin önünde (sağında): kabın ax'ı kedinin zemin noktasından
// BOWL_DX px sağda; mama ve su kabı aynı biçim, aynı yer. Duruş: arka bacaklar çömelir (patiler gövdenin altına,
// topuk yere yakın), kalça 6 px öne ve 12 px aşağı, ön bacaklar dik; boyun ve kafa kabın içine iner (ağız ≈ kabın
// ağız merkezi (16,5)). Kuyruk aşağı iner ve arka patilerin önüne dolanıp yerde öne uzanır (karenin soluna taşmasın;
// geçişte kuyruk kökten uca dalga gibi iner, uçlar hafif kıvrılır: karenin sol kenarına değmez).
export const BOWL_DX = 44;
const BOWL_TAIL = { tail0: -268, tail1: -8, tail2: -28, tail3: -32, tail4: -22, tail5: -8 };
const cumTail = (an) => TAIL_KEYS.reduce((acc, k, i) => (acc.push((i ? acc[i - 1] : 0) + an[k]), acc), []);
const TAIL_KEYS = ["tail0", "tail1", "tail2", "tail3", "tail4", "tail5"];
function bowlPose(deep = 0) {
  const p = standIdlePose(0);
  p.x += 6; p.y += 12;
  addAngles(p, { spine: 4, neck: 80 + deep, head: 75 + deep, earN: 2, earF: 2 });
  Object.assign(p.angles, BOWL_TAIL);
  p.shifts.tail0 = [...HUNT_TAIL_ROOT];
  p.tailFront = true;
  p.face = { ...p.face, clipGround: true };                     // bıyık zeminin altına inmesin (yalnız kap pozları)
  p.legs.hn = { ...p.legs.hn, paw: [36, G], hock: 50 };
  p.legs.hf = { ...p.legs.hf, paw: [41, G - 1], hock: 50 };
  return p;
}
const EAT_BASE = bowlPose(0), DRINK_BASE = bowlPose(3);
DRINK_BASE.face = { ...DRINK_BASE.face, eyeOpen: 0.5 };              // içerken gözler yarı kapalı (geçişte yavaşça kısılır)
// Ayakta → kaba eğilme (1,8 sn): önce kafa kaba bakar, sonra kalça iner/öne kayar, arka patiler sırayla öne basar.
const TO_BOWL_T = 1.8;
const CURL_K = 14;                                              // inişte uçları hafif kıvır: sol kenardan uzak
const toBowlPose = (base) => (t) => {
  const a = standIdlePose(0);
  if (t <= 0) return a;
  if (t >= TO_BOWL_T) return structuredClone(base);
  const p = moveBetween(t, a, base, [0.25, 1.7], { hn: [0.45, 0.95, 3], hf: [0.8, 1.3, 3] });
  const look = hump(t, 0, 0.35, 0.6, 1.2);                     // önce yalnız kafa kaba eğilir
  addAngles(p, { neck: 10 * look, head: 18 * look });
  // kuyruk kökten uca dalga gibi iner: her parçanın MUTLAK açısı kendi zamanında döner (kök önce). Uçlar sola dönerken
  // kök zaten aşağıda olduğundan kuyruk karenin soluna taşmaz.
  const absA = cumTail(a.angles), absB = cumTail(base.angles);
  const abs = absA.map((v, i) => v + (absB[i] - v) * phase(t, 0.25 + 0.18 * i, 0.9 + 0.18 * i));
  const curl = CURL_K * hump(t, 0.1, 0.5, 1.1, 1.6);
  abs.forEach((v, i) => { abs[i] = v + curl * (i + 0.5); });
  TAIL_KEYS.forEach((k, i) => { p.angles[k] = i ? abs[i] - abs[i - 1] : abs[0]; });
  const tail = phase(t, 0.3, 1.6);
  p.tailFront = tail > 0.8;
  p.face = { ...p.face, clipGround: true };
  return p;
};
// Yeme döngüsü (3,2 sn = 2 × 1,6): kafa mamaya dalar (lokma), biraz kalkar, 3 kez çiğner (ağız açılıp kapanır,
// kulaklar her çiğneyişte geriye kıpırdar, kafa küçük iner-kalkar), ikinci turda bir kez uzak kulak fiskesi.
const EAT_T = 3.2;
function eatPose(t) {
  const p = structuredClone(EAT_BASE);
  const c = t % 1.6, second = t >= 1.6;
  const dip = hump(c, 0.05, 0.3, 0.42, 0.62);                  // lokma: daha derine
  const up = hump(c, 0.5, 0.7, 1.35, 1.58);                    // çiğnerken kafa hafif kalkık
  const chew = c > 0.7 && c < 1.45 ? Math.max(0, Math.sin((TAU * (c - 0.7)) / 0.25)) : 0;
  addAngles(p, { neck: 6 * dip - 9 * up + 1.5 * chew, head: 5 * dip - 8 * up + 2 * chew, earN: -3 * chew, earF: -2 * chew });
  if (second) addAngles(p, earTwitch(t, 2.0, 1));
  p.breath = 0.5 - 0.5 * Math.cos((TAU * t) / 1.6);
  p.face = { ...p.face, mouth: chew > 0.6 ? 1 : 0 };
  return p;
}
// İçme döngüsü (2 sn, 12 fps): dil 0,25 sn'de bir suya iner-kalkar (lapping), kafa her vuruşta hafifçe iner-kalkar,
// gözler yarı kapalı.
const DRINK_T = 2, LAP = 0.25;
function drinkPose(t) {
  const p = structuredClone(DRINK_BASE);
  const k = Math.max(0, Math.sin((TAU * t) / LAP));
  addAngles(p, { neck: 1.5 * k, head: 2.5 * k, earN: 0.8 * Math.sin((TAU * t) / DRINK_T), earF: 0.8 * (Math.sin((TAU * t) / DRINK_T - 1) + Math.sin(1)) });
  p.breath = 0.5 - 0.5 * Math.cos((TAU * t) / DRINK_T);
  p.face = { ...p.face, tongue: k > 0.5 ? 1 : 0 };
  return p;
}
// Boş kabın başında bekleme (6,6 sn): oturur → kafa kaba eğilir, bakar (kulak kıpırtısı) → kalkıp izleyiciye döner
// (önden yüz) → "miyav" (ağız açılır, kafa hafif kalkar) → bir an bakar → tekrar kaba bakar → oturuşa döner.
const WAIT_T = 6.6;
const sitWaitPose = (t) => micro(sitIdlePose(0), WAIT_T, (t, p) => {
  const bowl = hump(t, 0.2, 0.9, 2.2, 2.7) + hump(t, 4.9, 5.4, 5.9, 6.5);
  const view = hump(t, 2.3, 2.9, 4.5, 5.0);
  const meow = hump(t, 3.2, 3.4, 3.85, 4.05);
  addAngles(p, { neck: 12 * bowl - 3 * meow, head: 28 * bowl - 8 * meow, earN: -4 * meow, earF: -3 * meow });
  addAngles(p, earTwitch(t, 1.5, 0.8));
  p.face = { ...p.face, view, mouth: t > 3.3 && t < 3.95 ? 1 : 0 };
})(t);

// ---------------------------------------------------------------------------------------------
// Adım 9 — ense tutma (drag_scruff): kullanıcı kediyi sürüklerken kedi ENSESİNDEN asılı. Ense noktası (SCRUFF.nape)
// her karede aynı piksel; gövde onun çevresinde sarkar. Gövde dikey (sırt solda, karın sağda), kafa öne bakar, ön
// patiler bilekten bükük aşağı sarkar, arka bacaklar gevşek, kuyruk aşağı sarkıp ucu öne kıvrılır.
// Eğim basamakları (lean): sürükleme yönünün tersine sallanır. lean > 0 = kedinin baktığı yöne çekiliyor → gövde,
// bacaklar ve kuyruk geride (solda) kalır. Her basamakta küçük bir sarkma döngüsü (sarkaç: gövde ±, bacaklar ve
// kuyruk gecikmeli).
export const SCRUFF = { nape: [45, 21], loop: 12, fps: 10, step: 9, order: [0, 1, 2, -1, -2] };
const NAPE_LOCAL = [-1.5, -5.4];                                // boyun kemiği çerçevesinde ense (sırt tarafı)
const SCRUFF_ROT = -82;
function scruffPose(lean, t) {
  const T = SCRUFF.loop / SCRUFF.fps, ph = (TAU * t) / T;
  const sw = Math.sin(ph), lag = Math.sin(ph - 0.9), lag2 = Math.sin(ph - 1.7);
  const p = structuredClone(stand);
  p.rot = SCRUFF_ROT + SCRUFF.step * lean + 1.6 * sw;
  Object.assign(p.angles, { spine: 3, chest: -2, neck: 112 - 0.5 * SCRUFF.step * lean, head: 6 + 0.35 * SCRUFF.step * lean + 1.2 * sw,
    earN: -6, earF: -6 });
  // kuyruk: kök aşağı (hafif geride), uca doğru öne kıvrık; sürüklemede geride kalır, sarkaçta gecikmeli
  const tl = 12 * lean + 5 * lag2;
  Object.assign(p.angles, { tail0: 96 + tl, tail1: -14 - 0.3 * tl, tail2: -22, tail3: -36 - 3 * lag2, tail4: -42, tail5: -42 });
  p.body = { ...p.body, sy: 0.74, tuck: 4.5, fat: -2 };
  p.face = { eyeOpen: 1, mouth: 0, tongue: 0 };
  p.breath = 0.5 - 0.5 * Math.cos(ph);
  // ense sabit: x/y'yi ensenin SCRUFF.nape'ye oturacağı yere koy
  p.x = 0; p.y = 0;
  const j0 = worldTransforms(rig, p, { joints: true }).joint;
  const n0 = apply(j0.get("neck"), NAPE_LOCAL);
  p.x = SCRUFF.nape[0] - n0[0]; p.y = SCRUFF.nape[1] - n0[1];
  const j = worldTransforms(rig, p, { joints: true }).joint;
  const at = (b) => apply(j.get(b), [0, 0]);
  const back = -3.2 * lean;                                     // sürüklemede patiler geride kalır
  for (const [k, sh, dx, dy, ph2] of [["fn", "shoulder_n", 3, 21, 0], ["ff", "shoulder_f", 0, 21.5, 0.5]]) {
    const s = at(sh), q = Math.sin(ph - 1.1 - ph2);
    const pa = 78 + 4 * q, r = (pa * Math.PI) / 180;            // bilek = patinin üstü (wristAt, konmada ayakta poza akar)
    p.legs[k] = { paw: [s[0] + dx + back + 1.2 * q, s[1] + dy], state: "lift", pawAng: pa, onGround: false,
      wristAt: [-1.6 * Math.cos(r) + 2.6 * Math.sin(r), -3.2] };
  }
  for (const [k, hp, dx, dy, ph2] of [["hn", "hip_n", 4, 24, 0], ["hf", "hip_f", 6, 23, 0.6]]) {
    const h = at(hp), q = Math.sin(ph - 1.4 - ph2);
    p.legs[k] = { paw: [h[0] + dx + 1.3 * back + 1.6 * q, h[1] + dy], hock: 14 + 3 * q, state: "lift", pawAng: 62 + 4 * q, onGround: false };
  }
  return p;
}
const scruffFrames = () => SCRUFF.order.flatMap((lean) =>
  Array.from({ length: SCRUFF.loop }, (_, i) => ({ pose: scruffPose(lean, i / SCRUFF.fps), ms: Math.round(1000 / SCRUFF.fps),
    ax: GROUND_POINT[0], ay: GROUND_POINT[1], dx: 0 })));

// Bırakınca konma (scruff_land, 1,5 sn, 12 fps): asılı pozdan (drag_scruff kare 0) birkaç px düşer, önce arka patiler
// yere değer, gövde öne devrilir, ön patiler iner, ayakta durur (son kare stand_idle ilk karesi). Arka patiler
// yerinde kalsın diye pencere LAND_D px ileri kayar. Uygulama: bırakınca pencereyi zemine dek düşürür (drag_scruff
// karesi zemin noktasıyla zemine değince) sonra bunu oynatır.
export const SCRUFF_LAND = { T: 1.5, fps: 12, D: 24 };
const scruffLandWin = (t) => Math.round(SCRUFF_LAND.D * easeInOut(clamp01((t - 0.2) / 0.95)));
const SCRUFF_LAND_KEYS = (() => {
  const D = SCRUFF_LAND.D, h = scruffPose(0, 0);
  const drop = structuredClone(h);
  drop.y += 4; drop.legs = structuredClone(h.legs);
  for (const L of Object.values(drop.legs)) L.paw = [L.paw[0], L.paw[1] + 4];
  drop.legs.hn = { ...drop.legs.hn, paw: [44, G], hock: 20, state: "stand", pawAng: 0, onGround: true };
  drop.legs.hf = { ...drop.legs.hf, paw: [50, G - 1], hock: 20, state: "stand", pawAng: 0, onGround: true };
  drop.angles.earN = drop.angles.earF = -8;
  const tip = structuredClone(drop);
  Object.assign(tip, { x: 50, y: 75, rot: -42 });
  Object.assign(tip.angles, { neck: 50, head: 8 });
  tip.legs.hn = { ...tip.legs.hn, paw: [44, G], hock: 26 };
  tip.legs.hf = { ...tip.legs.hf, paw: [50, G - 1], hock: 26 };
  tip.legs.fn = { ...tip.legs.fn, paw: [86, 84], pawAng: 40 };
  tip.legs.ff = { ...tip.legs.ff, paw: [81, 86], pawAng: 40 };
  const end = shiftPose(standIdlePose(0), D);
  const touch = structuredClone(end);
  touch.y += 4; touch.rot = 4;
  addAngles(touch, { neck: 6, head: 10, earN: -6, earF: -6 });
  const settle = structuredClone(end);
  settle.y += 1;
  return [{ t: 0, pose: h }, { t: 0.2, pose: drop, ease: easeIn }, { t: 0.55, pose: tip }, { t: 0.85, pose: touch },
    { t: 1.15, pose: settle }, { t: SCRUFF_LAND.T, pose: end }];
})();
// Kuyruk ayrı: kök aşağıdan (96°) geriye-yukarı (−116 ≡ 244°) döner; yolun ortasında sıkıca yukarı kıvrılır ki
// arkaya (karenin soluna) uzanmasın ve yere değmesin.
// Kuyruk: önce öne kıvrık (pre), gövde dikleşirken kökü gövdeyle döner (rk), sonra yukarı süpürülür (curl).
export const LAND_TAIL = { A: scruffPose(0, 0).angles, B: stand.angles, root: [0.6, 1], segs: [0.6, 1], arc: [0.6, 1.1], curl: 80, pre: -30, preEnd: 0.9 };
function scruffLandWorld(t) {
  const p = sampleAnimation(SCRUFF_LAND_KEYS, t), L = LAND_TAIL;
  const u0 = phase(t, ...L.root), u1 = phase(t, ...L.segs);
  const c = Math.sin(Math.PI * phase(t, ...L.arc)) * L.curl + Math.sin(Math.PI * phase(t, 0, L.preEnd)) * L.pre;
  p.angles.tail0 = lerpN(L.A.tail0, L.B.tail0 + 360, u0) + (p.rot - SCRUFF_ROT) * (1 - u0);
  for (const k of TAIL_KEYS.slice(1)) p.angles[k] = lerpN(L.A[k], L.B[k], u1) + c;
  return p;
}

// ---------------------------------------------------------------------------------------------
// Adım 9 C: kum kabı (eki-4). Kap `prop_litter_box` (88×26, ax 44): kedi sağa bakarken kabın ax'ı, litter_in'in ilk
// karesinde kedinin zemin noktasından LITTER.DX px sağda. Kabın içinde patiler kumda: zemin satırından LITTER.up px
// yukarıda (kap satırı 11, ön duvarın hemen üstü) ve kedinin zemin noktası kabın ax'ına denk gelir.
// Zincir: stand_idle → litter_in → litter_squat (döngü) → litter_cover → litter_out → stand_idle.
export const LITTER = { DX: 69, IN: 69, OUT: 70, up: 13, fps: 12 };
const BODY_L = 52;                                              // ön-arka pati arası (gövde eğimi için)
const lift = (p, dy) => { p.y -= dy; for (const L of Object.values(p.legs)) L.paw = [L.paw[0], L.paw[1] - dy]; return p; };
const BOX_STAND = lift(standIdlePose(0), LITTER.up);
const LITTER_TAIL = { tail0: -108, tail1: 2, tail2: 6, tail3: 10, tail4: 12, tail5: 12 };
// Çömelme: kalça 11 px iner, arka patiler gövdenin altına öne gelir (topuk derin), ön bacaklar dik; kuyruk dik-geri
// sabit; kulaklar hafif geride, gözler yarı kapalı (dalgın).
const SQUAT = (() => {
  const p = structuredClone(BOX_STAND);
  p.y += 11; p.x += 3;
  p.rot = -(Math.atan2(11, BODY_L) * 180) / Math.PI;
  addAngles(p, { neck: 6, head: 4, earN: -5, earF: -5 });
  Object.assign(p.angles, LITTER_TAIL);
  p.legs.hn = { ...p.legs.hn, paw: [p.legs.hn.paw[0] + 7, p.legs.hn.paw[1]], hock: 58 };
  p.legs.hf = { ...p.legs.hf, paw: [p.legs.hf.paw[0] + 7, p.legs.hf.paw[1]], hock: 58 };
  p.face = { ...p.face, eyeOpen: 0.45 };
  return p;
})();
/**
 * Dünyada pati planlı yürüyüş: gövde x = bodyX(t); her pati plan[leg] = [[t0, t1, [x, y], yay], ...] adımlarıyla
 * yer değiştirir (adım dışında yerinde). Gövde yüksekliği ve eğimi patilerin bastığı yüzeyden (yay hariç) gelir:
 * ön uç kumdaysa göğüs kalkar.
 */
/** Gövde x'i patilerden: dört patinin başlangıca göre ortalama ilerlemesi (adımlarla uyumlu, kaymaz). */
function planX(a, plan) {
  return (t) => {
    let sum = 0;
    for (const [leg, steps] of Object.entries(plan)) {
      let x = a.legs[leg].paw[0];
      for (const [t0, t1, to] of steps) {
        if (t >= t1) { x = to[0]; continue; }
        if (t > t0) x += (to[0] - x) * phase(t, t0, t1);
        break;
      }
      sum += x - a.legs[leg].paw[0];
    }
    return a.x + sum / Object.keys(plan).length;
  };
}
function footWalk(a, plan, bodyX = planX(a, plan)) {
  return (t) => {
    const p = structuredClone(a);
    p.x = bodyX(t);
    const h = {};
    for (const [leg, steps] of Object.entries(plan)) {
      const L = p.legs[leg], y0 = a.legs[leg].paw[1];
      let cur = a.legs[leg].paw, pos = cur, sup = cur[1], air = 0;
      for (const [t0, t1, to, lf] of steps) {
        if (t >= t1) { cur = pos = to; sup = to[1]; continue; }
        if (t > t0) {
          const u = phase(t, t0, t1);
          pos = stepPaw(cur, to, u, lf); sup = cur[1] + (to[1] - cur[1]) * u; air = Math.sin(Math.PI * u);
        }
        break;
      }
      L.paw = [...pos];
      L.onGround = air === 0;
      if (leg[0] === "h") { L.hock = (L.hock ?? 0) + 18 * air; L.pawAng = 30 * air; }
      else L.pawAng = 55 * air;
      h[leg] = y0 - sup;
    }
    const hf = Math.min(h.fn, h.ff), hb = Math.min(h.hn, h.hf);   // alçaktaki pati belirler (yüksekteki bükülür)
    p.y = a.y - hb;                                 // kalça kökü arka destek kadar kalkar; ön fark eğimle
    p.rot = a.rot - (Math.atan2(hf - hb, BODY_L) * 180) / Math.PI;
    p.angles.tail0 += 0.6 * Math.abs(p.rot - a.rot);  // eğimde kuyruk dikleşir (sol kenara değmez)
    return p;
  };
}
const glide = (t, t0, t1) => { const u = clamp01((t - t0) / (t1 - t0)); return u - Math.sin(TAU * u) / TAU; };
// Kaba giriş (3,6 sn): kaba bakar, ön patiler duvarı aşıp kuma basar (göğüs kalkar), iki adım daha, arka patiler
// duvarı aşar, kumda durur, çömelir. Duvar dünyada x 78–82 (ilk karede), üst satırı zeminden 13 px yukarıda.
const LIN = { T: 3.6, walk: [0.45, 2.75] };
const LIN_PLAN = (() => {
  const S = G - LITTER.up;                                     // kumdaki yakın pati satırı (uzak: S − 1)
  return {
    hn: [[0.5, 0.85, [42, G], 3], [1.2, 1.55, [66, G], 3], [1.95, 2.35, [89.1, S], 10]],
    fn: [[0.65, 1.0, [95, S], 14], [1.35, 1.7, [118, S], 4], [2.1, 2.45, [141.7, S], 4]],
    hf: [[0.8, 1.15, [49, G - 1], 3], [1.5, 1.85, [71, G - 1], 3], [2.2, 2.6, [96, S - 1], 10]],
    ff: [[0.78, 1.18, [89, S - 1], 14], [1.55, 1.9, [112, S - 1], 4], [2.25, 2.6, [135.5, S - 1], 4]],
  };
})();
const linX = planX(standIdlePose(0), LIN_PLAN);
const linWalk = footWalk(standIdlePose(0), LIN_PLAN, linX);
const linWin = (t) => Math.round(Math.min(linX(t), linX(LIN.walk[1])) - 30.5);
function litterInWorld(t) {
  const D = LITTER.IN;
  let p;
  if (t < 2.75) p = linWalk(t);
  else p = moveBetween(t, shiftPose(structuredClone(BOX_STAND), D), shiftPose(structuredClone(SQUAT), D), [2.8, 3.5],
    { hn: [2.85, 3.15, 2], hf: [3.0, 3.3, 2] });
  const look = hump(t, 0, 0.35, 0.7, 1.1);                     // önce kaba bakar
  addAngles(p, { neck: 12 * look, head: 16 * look });
  // kuyruk: ayaktaki dik kuyruktan çömelme kuyruğuna (çömelirken)
  const u = phase(t, 2.7, 3.5);
  for (const k of TAIL_KEYS) p.angles[k] = lerpN(p.angles[k], LITTER_TAIL[k], u);
  return p;
}
// Çömelme döngüsü (2,4 sn): iki kez ıkınır (kalça 1 px iner, kulaklar geri), kuyruk ucu titrer; kare 0 = SQUAT.
const SQUAT_T = 2.4;
const squatPose = micro(SQUAT, SQUAT_T, (t, p) => {
  const k = Math.sin((TAU * 2 * t) / SQUAT_T) ** 2;
  p.y += 1 * k;
  addAngles(p, { earN: -3 * k, earF: -3 * k, tail5: 6 * Math.sin((TAU * 3 * t) / SQUAT_T), tail4: 3 * Math.sin((TAU * 3 * t) / SQUAT_T - 0.6) });
  p.breath = 0.5 - 0.5 * Math.cos((TAU * t) / SQUAT_T);
});
// Örtme (4,6 sn): kalkar, kuma eğilir, ön patilerle 3 kez kumu geriye çeker (yakın, uzak, yakın), koklar, doğrulur.
// Uygulama kabı bu animasyonun başında `used` durumuna geçirir. Son kare = litter_out'un ilk karesi (BOX_STAND).
const COVER = { T: 4.6, strokes: [["fn", 1.2], ["ff", 1.9], ["fn", 2.6]], dur: 0.7 };
function scrape(rest, u) {
  const R = [rest[0] + 10, rest[1] - 5], F = [rest[0] + 10, rest[1]], B = [rest[0] - 9, rest[1]];
  if (u < 0.3) return stepPaw(rest, R, easeInOut(u / 0.3), 3);
  if (u < 0.4) return stepPaw(R, F, easeInOut((u - 0.3) / 0.1), 0);
  if (u < 0.75) return stepPaw(F, B, easeInOut((u - 0.4) / 0.35), 0);
  return stepPaw(B, rest, easeInOut((u - 0.75) / 0.25), 4);
}
function coverPose(t) {
  if (t <= 0) return structuredClone(SQUAT);
  if (t >= COVER.T) return structuredClone(BOX_STAND);
  const p = moveBetween(t, SQUAT, BOX_STAND, [0, 0.8], { hn: [0.1, 0.45, 2], hf: [0.3, 0.65, 2] });
  const u = phase(t, 0, 0.8);
  for (const k of TAIL_KEYS) p.angles[k] = lerpN(LITTER_TAIL[k], BOX_STAND.angles[k], u);
  p.face = { ...p.face, eyeOpen: 0.45 + 0.55 * u };
  const bend = hump(t, 0.7, 1.15, 3.7, 4.3);
  addAngles(p, { neck: 34 * bend, head: 30 * bend, earN: 3 * bend, earF: 3 * bend });
  p.rot += 3 * bend;
  for (const [leg, t0] of COVER.strokes) {
    const v = clamp01((t - t0) / COVER.dur);
    if (v > 0 && v < 1) {
      p.legs[leg].paw = scrape(BOX_STAND.legs[leg].paw, v);
      p.legs[leg].onGround = v > 0.3 && v < 0.75;
      p.legs[leg].pawAng = v < 0.3 || v > 0.75 ? 40 * Math.sin(Math.PI * v) : 0;
    }
  }
  const sniff = hump(t, 3.3, 3.4, 3.6, 3.75);
  addAngles(p, { head: 4 * sniff * Math.sin(TAU * 6 * t) });
  return p;
}
// Çıkış (3,2 sn): ön patiler duvarı aşıp yere iner (göğüs iner), yürür, arka patiler duvarı aşar; stand_idle.
// Duvar ilk karede x 82–86.
const LOUT = { T: 3.2, walk: [0.2, 2.6] };
const LOUT_PLAN = (() => {
  const S = G - LITTER.up;
  return {
    fn: [[0.3, 0.7, [97, G], 9], [1.05, 1.4, [120, G], 4], [1.8, 2.15, [142.7, G], 4]],
    hn: [[0.45, 0.8, [44, S], 3], [1.2, 1.55, [68, S], 3], [1.95, 2.35, [90.1, G], 14]],
    ff: [[0.55, 0.95, [93, G - 1], 12], [1.2, 1.55, [116, G - 1], 4], [2.0, 2.35, [136.5, G - 1], 4]],
    hf: [[0.7, 1.05, [50, S - 1], 3], [1.35, 1.7, [72, S - 1], 3], [2.2, 2.6, [97, G - 1], 9]],
  };
})();
const loutX = planX(BOX_STAND, LOUT_PLAN);
const loutWalk = footWalk(BOX_STAND, LOUT_PLAN, loutX);
const loutWin = (t) => Math.round(loutX(t) - BOX_STAND.x);

// Adım 9 C2: kapaklı kum kabı (eki-4, önerilen). Kap `prop_litter_hooded` (100×88, ax 44, ay 87): kapı kabın SOL ucunda
// (kedinin geldiği yan), kapı düzlemi = sol dış duvar (kap x 5 → ekranda ax − 39). Tepsi açık kabınkiyle aynı
// yükseklikte (duvar 14 px, kum +13). Kedi kapı düzlemini geçen kısmıyla kaybolur: o kısım kedinin karesinden
// silinir (pose.clip) — uygulama kabı çizer, kediyi üstüne koyar, ön katman gerekmez.
// litter_hooded_in: açık kaptaki girişin bir adım (HOOD.pre px) geriden başlayan hâli. Kap ax'ı = kare 0'ın zemin
// x'i + HOOD.DX (92); kare 0 = stand_idle; son kareler boş (kedi içeride; toplam dx 95).
// Kedi içerideyken uygulama kabı `wobble` durumunda sallar, sonra litter_hooded_out: kedi TERS yöne bakarak aynı
// kapıdan çıkar. Kanonik (sağa bakan) karede kap aynalı düşünülür (kapı sağda, düzlem ekranda ax + 39): kare 0'ın
// zemin x'i = kap ax'ı − 33. Uygulama sola bakışta kareyi zemin noktası çevresinde aynalar → kare 0'ın zemin x'i =
// kap ax'ı + 33. Kare 0–8 boş, son kare = stand_idle (toplam dx 129). HOUT.off: içerideyken kedi 10 px sağda çizilir
// (geride yatan kuyruk karenin sol kenarına taşmasın), dx ile telafi edilir, son 0,25 s'de sıfırlanır.
export const HOOD = { DX: LITTER.DX + 23, pre: 23, fps: 12, doorIn: 101, doorOut: 87 };
// kapıdan geçerken kuyruk sırtın üstünde öne yatık (kare kenarına taşmaz; kapı sütununda en üst piksel y 38 → kapı
// ağzı zeminden ~72 px yeterli)
export const HOOD_TAIL = { tail0: -55, tail1: 8, tail2: 10, tail3: 10, tail4: 8, tail5: 6 };
// çıkışta kuyruk geride-aşağıda (gövde basamaktan inerken eğilir, dik kuyruk kapı ağzının üstünden geçerdi); kapıdan
// tümüyle çıkınca ayaktaki kuyruğa kalkar
export const HOOD_TAIL_OUT = { tail0: -280, tail1: 0, tail2: -10, tail3: 12, tail4: 8, tail5: 6 };
const preStride = (a, dx, times) => Object.fromEntries(Object.entries(times).map(([leg, [t0, t1, lf]]) =>
  [leg, [[t0, t1, [a.legs[leg].paw[0] + dx, a.legs[leg].paw[1]], lf]]]));
const delayPlan = (plan, dt) => Object.fromEntries(Object.entries(plan).map(([leg, st]) =>
  [leg, st.map(([t0, t1, to, lf]) => [t0 + dt, t1 + dt, to, lf])]));
const joinPlans = (a, b) => Object.fromEntries(Object.keys(a).map((k) => [k, [...a[k], ...b[k]]]));
const shiftPlan = (plan, dx) => Object.fromEntries(Object.entries(plan).map(([leg, st]) =>
  [leg, st.map(([t0, t1, to, lf]) => [t0, t1, [to[0] + dx, to[1]], lf])]));
// giriş: bir adım geriden + açık kaptaki giriş + kumda bir adım daha (kalça ve kuyruk kapıyı tümüyle geçsin)
const HIN = { T: 3.4, pre: 0.7 };
const HIN_PLAN = (() => {
  const lin = shiftPlan(LIN_PLAN, HOOD.pre), endA = { legs: Object.fromEntries(Object.entries(lin).map(([k, st]) => [k, { paw: st.at(-1)[2] }])) };
  return joinPlans(joinPlans(
    preStride(standIdlePose(0), HOOD.pre, { hn: [0.45, 0.8, 3], fn: [0.6, 0.95, 4], hf: [0.75, 1.1, 3], ff: [0.75, 1.1, 4] }),
    delayPlan(lin, HIN.pre)),
    preStride(endA, HOOD.pre, { fn: [3.3, 3.65, 4], hn: [3.45, 3.8, 3], ff: [3.5, 3.85, 4], hf: [3.6, 3.95, 3] }));
})();
const hinX = planX(standIdlePose(0), HIN_PLAN);
const hinWalk = footWalk(standIdlePose(0), HIN_PLAN, hinX);
const hinWin = (t) => Math.round(hinX(t) - standIdlePose(0).x);
function hoodInPose(t) {
  if (t <= 0) return standIdlePose(0);
  const p = hinWalk(t);
  const look = hump(t, 0, 0.3, 0.55, 0.9);                      // kapıya bakar
  addAngles(p, { neck: 8 * look, head: 10 * look });
  const u = phase(t, 1.2, 2.4);
  for (const k of TAIL_KEYS) p.angles[k] = lerpN(p.angles[k], HOOD_TAIL[k], u);
  const w = hinWin(t);
  return { ...shiftPose(p, -w), clip: [HOOD.doorIn - w, 1] };
}
// Çıkış: içeride bir adım geriden (HOOD.pre) başlar, sonra açık kaptaki çıkışla aynı adımlar.
// off: çıkış boyunca kedi karede OFF px sağda çizilir (geride yatık kuyruk sol kenara taşmasın), pencere aynı kadar
// solda (dx telafi eder → dünyada konum aynı); sonda, kedi dururken, 0'a iner.
export const HOUT = { T: 5.0, pre: 0.7, tail: [4.0, 4.6], off: 10, curl: 60 };
const HOUT_START = shiftPose(structuredClone(BOX_STAND), -HOOD.pre);
const HOUT_PLAN = joinPlans(
  preStride(HOUT_START, HOOD.pre, { fn: [0.15, 0.5, 3], hn: [0.3, 0.65, 3], ff: [0.4, 0.75, 3], hf: [0.55, 0.9, 3] }),
  delayPlan(LOUT_PLAN, HOUT.pre));
// dışarıda bir adım daha: kuyruk da kapıdan çıksın
for (const [leg, t0, t1] of [["fn", 3.3, 3.65], ["hn", 3.45, 3.8], ["ff", 3.5, 3.85], ["hf", 3.6, 3.95]]) {
  const last = HOUT_PLAN[leg].at(-1)[2];
  HOUT_PLAN[leg].push([t0, t1, [last[0] + HOOD.pre + 4, last[1]], leg[0] === "h" ? 3 : 4]);   // +4: kuyruk ucu da kapıdan çıksın
}
const houtX = planX(HOUT_START, HOUT_PLAN);
const houtWalk = footWalk(HOUT_START, HOUT_PLAN, houtX);
const houtWin = (t) => Math.round(houtX(t) - BOX_STAND.x) - Math.round(HOUT.off * (1 - phase(t, HOUT.T - 0.25, HOUT.T - 0.05)));
function hoodOutPose(t) {
  if (t >= HOUT.T) return standIdlePose(0);
  const p = houtWalk(t);
  const u = phase(t, ...HOUT.tail);                                // kuyruk kapıyı geçince ayaktaki kuyruğa
  for (const k of TAIL_KEYS) p.angles[k] = lerpN(HOOD_TAIL_OUT[k], p.angles[k], u);
  addAngles(p, { tail1: HOUT.curl * Math.sin(Math.PI * u), tail2: HOUT.curl * Math.sin(Math.PI * u) });   // kalkarken kıvrılır (geride yatay geçmesin)
  const w = houtWin(t);
  return { ...shiftPose(p, -w), clip: [HOOD.doorOut - w, -1] };
}
const hoodAnim = (name, T, fn, win) => procFrames({ name, loop: false, duration: T, fps: HOOD.fps, fn,
  dx: (i) => { const n = Math.round(T * HOOD.fps), at = (k) => (k / n) * T; return win(at(i + 1)) - win(at(i)); } });

// ---------------------------------------------------------------------------------------------
// Adım 10 — sevme (TASLAK, onay bekliyor). Kullanıcı kediye tıklayınca sevilir: oturuşta kafa ele doğru kalkar,
// gözler kısılır (memnun), kulaklar gevşer; el başı okşadıkça kafa hafifçe iner-kalkar, mırlama = göğüste hızlı
// 1 px titreşim + yavaş nefes, kuyruk ucu yavaşça salınır, döngüde bir yavaş göz kırpma.
//   sit_to_pet (0,8 sn) → pet_purr (döngü 3,2 sn, 15 fps) → pet_to_sit (0,8 sn). Uçlar sit_idle ilk karesi.
// head_rub (3,6 sn, mikro): oturuşta öne uzanıp kafasını/yanağını imlece (ele) iki kez sürter, gözler kapalı;
//   sit_idle ilk karesiyle başlar ve biter.
export const PET = { T: 3.2, fps: 15, inT: 0.8, stroke: 1.6, purr: 0.35, eyes: 0.45 };
function petBase() {
  const p = structuredClone(sitIdlePose(0));
  addAngles(p, { head: -8, neck: -3, earN: -6, earF: -4 });
  p.face = { ...p.face, eyeOpen: PET.eyes };
  return p;
}
function petPurrPose(t) {
  const p = petBase();
  const s = Math.sin((TAU * t) / PET.stroke);                    // el okşaması: bastırınca kafa iner, el geçince kalkar
  const w = Math.sin((TAU * t) / PET.T);
  addAngles(p, { head: 4 * s, neck: 2 * Math.sin((TAU * t) / PET.stroke - 0.5), earN: -5 * Math.max(0, s), earF: -3 * Math.max(0, s),
    tail4: 6 * w, tail5: 8 * Math.sin((TAU * t) / PET.T - 0.6) + 8 * Math.sin(0.6) });
  const i = Math.round(t * PET.fps);
  const purr = i % 2 ? PET.purr : 0;                             // mırlama: kare aşırı göğüs titreşimi (7,5 Hz)
  p.breath = 0.5 - 0.5 * Math.cos((TAU * t) / PET.T) + purr;
  p.face = { ...p.face, eyeOpen: PET.eyes * (1 - hump(t, 2.0, 2.25, 2.6, 2.85)) };
  return p;
}
function sitToPetPose(t) {
  const a = sitIdlePose(0), b = petPurrPose(0);
  if (t <= 0) return structuredClone(a);
  if (t >= PET.inT) return b;
  return lerpPose(a, b, easeInOut(t / PET.inT), linear);
}
export const HR = { T: 3.6, fps: 12, rubs: [[1.0, 1.8], [1.85, 2.65]] };
const headRubPose = (t) => micro(sitIdlePose(0), HR.T, (t, p) => {
  const lean = hump(t, 0.2, 0.85, 2.8, 3.45);
  let r = 0;
  for (const [a, b] of HR.rubs) if (t > a && t < b) r = Math.sin((Math.PI * (t - a)) / (b - a)) ** 2;
  addAngles(p, { spine: 7 * lean, neck: 5 * lean + 6 * r, head: -6 * lean - 14 * r, earN: -8 * lean, earF: -5 * lean, tail4: -6 * lean, tail5: -8 * lean });
  const [nx, ny] = p.shifts?.neck || [0, 0];
  p.shifts = { ...p.shifts, neck: [nx + 2.5 * lean + 1.5 * r, ny - 1 * r] };
  const eyes = 1 - 0.55 * phase(t, 0.5, 0.9) * (1 - phase(t, 2.9, 3.3));
  p.face = { ...p.face, eyeOpen: r > 0.2 ? 0 : eyes, view: 0.3 * r };
})(t);

export const anims = {
  walk,
  sit_idle: () => procFrames({ name: "sit_idle", loop: true, duration: 12, fps: 8, fn: sitIdlePose }),
  sleep: () => procFrames({ name: "sleep", loop: true, duration: 10.8, fps: 8, fn: sleepPose }),
  sleep_curl: () => procFrames({ name: "sleep_curl", loop: true, duration: 11.4, fps: 8, fn: curlPose }),
  sleep_side: () => procFrames({ name: "sleep_side", loop: true, duration: 10.2, fps: 8, fn: sidePose }),
  sleep_to_curl: turnTransition("sleep_to_curl", sleep, sleepCurl),
  curl_to_sleep: turnTransition("curl_to_sleep", sleepCurl, sleep),
  sleep_to_side: transition("sleep_to_side", sleep, sleepSide),
  side_to_sleep: transition("side_to_sleep", sleepSide, sleep),
  sleep_twitch: () => procFrames({ name: "sleep_twitch", loop: false, duration: 1.8, fps: 12, fn: twitchPose }),
  sit_ear_twitch: () => procFrames({ name: "sit_ear_twitch", loop: false, duration: 1.6, fps: 15, fn: sitEarTwitchPose }),
  sleep_sigh: () => procFrames({ name: "sleep_sigh", loop: false, duration: 3.4, fps: 10, fn: sighPose }),
  walk_sniff: walkSniff,
  stand_idle: () => procFrames({ name: "stand_idle", loop: true, duration: 12, fps: 8, fn: standIdlePose }),
  stand_blink: () => procFrames({ name: "stand_blink", loop: false, duration: 0.6, fps: 12, fn: blinkOf(standIdlePose(0)) }),
  sit_blink: () => procFrames({ name: "sit_blink", loop: false, duration: 0.6, fps: 12, fn: blinkOf(sitIdlePose(0)) }),
  stand_to_sit: () => procFrames({ name: "stand_to_sit", loop: false, duration: SIT_T, fps: 10, fn: standToSitPose }),
  sit_to_stand: () => procFrames({ name: "sit_to_stand", loop: false, duration: SIT_T, fps: 10, fn: sitToStandPose }),
  stand_to_walk: () => procFrames({ name: "stand_to_walk", loop: false, duration: S2W_N / 12, fps: 12, fn: standToWalkPose, dx: (i) => S2W_DX[i] }),
  turn: () => procFrames({ name: "turn", loop: false, duration: TURN_T, fps: 12, fn: turnPose }),
  loaf_idle: () => procFrames({ name: "loaf_idle", loop: true, duration: 12, fps: 8, fn: loafIdlePose }),
  loaf_blink: () => procFrames({ name: "loaf_blink", loop: false, duration: 0.6, fps: 12, fn: blinkOf(loafIdlePose(0)) }),
  sit_to_loaf: () => procFrames({ name: "sit_to_loaf", loop: false, duration: LOAF_T, fps: 10, fn: sitToLoafPose }),
  loaf_to_sit: () => procFrames({ name: "loaf_to_sit", loop: false, duration: LOAF_T, fps: 10, fn: loafToSitPose }),
  loaf_to_sleep: () => procFrames({ name: "loaf_to_sleep", loop: false, duration: DOZE_T, fps: 10, fn: loafToSleepPose }),
  sleep_to_loaf: () => procFrames({ name: "sleep_to_loaf", loop: false, duration: WAKE_T, fps: 10, fn: sleepToLoafPose }),
  sit_yawn: () => procFrames({ name: "sit_yawn", loop: false, duration: YAWN_T, fps: 10, fn: sitYawnPose }),
  sit_lick: () => procFrames({ name: "sit_lick", loop: false, duration: LICK_T, fps: 10, fn: sitLickPose }),
  loaf_lick: () => procFrames({ name: "loaf_lick", loop: false, duration: LICK_T, fps: 10, fn: loafLickPose }),
  stand_stretch: () => procFrames({ name: "stand_stretch", loop: false, duration: SSTR_T, fps: 10, fn: standStretchPose }),
  loaf_stretch: () => procFrames({ name: "loaf_stretch", loop: false, duration: LSTR_T, fps: 10, fn: loafStretchPose }),
  stand_look_around: () => procFrames({ name: "stand_look_around", loop: false, duration: LOOK_T, fps: 10, fn: standLookPose }),
  sit_look_around: () => procFrames({ name: "sit_look_around", loop: false, duration: LOOK_T, fps: 10, fn: sitLookPose }),
  loaf_look_around: () => procFrames({ name: "loaf_look_around", loop: false, duration: LOOK_T, fps: 10, fn: loafLookPose }),
  sit_tail_swish: () => procFrames({ name: "sit_tail_swish", loop: false, duration: SWISH_T, fps: 10, fn: sitSwishPose }),
  loaf_tail_swish: () => procFrames({ name: "loaf_tail_swish", loop: false, duration: SWISH_T, fps: 10, fn: loafSwishPose }),
  stand_tail_swish: () => procFrames({ name: "stand_tail_swish", loop: false, duration: SWISH_T, fps: 10, fn: standSwishPose }),
  wall_scratch: () => procFrames({ name: "wall_scratch", loop: false, duration: WS_T, fps: 10, fn: wallScratchPose }),
  stand_to_stalk: () => procFrames({ name: "stand_to_stalk", loop: false, duration: S2STK_T, fps: 10, fn: standToStalkPose }),
  stalk: () => ({ name: "stalk", view: "side", loop: true,
    frames: Array.from({ length: STALK.N }, (_, f) => ({ pose: stalkPose(f), ms: 100, ax: GROUND_POINT[0], ay: GROUND_POINT[1], dx: STALK.dx })) }),
  stalk_to_stand: () => procFrames({ name: "stalk_to_stand", loop: false, duration: S2STK_T, fps: 10, fn: (t) => standToStalkPose(S2STK_T - t) }),
  stalk_to_crouch: () => procFrames({ name: "stalk_to_crouch", loop: false, duration: STK2C_T, fps: 10, fn: stalkToCrouchPose }),
  crouch: () => procFrames({ name: "crouch", loop: true, duration: CROUCH_T, fps: 10, fn: crouchPose }),
  crouch_wiggle: () => procFrames({ name: "crouch_wiggle", loop: false, duration: WIG_T, fps: 15, fn: crouchWigglePose }),
  pounce: () => worldAnim("pounce", POUNCE.T, POUNCE.fps, pounceWorld, pounceWin, CROUCH, LAND),
  pounce_caught: () => worldAnim("pounce_caught", CAUGHT.T, 10, caughtWorld, resWin(CAUGHT.sit), LAND, sitIdlePose(0)),
  pounce_missed: () => worldAnim("pounce_missed", MISSED.T, 10, missedWorld, resWin(MISSED.sit), LAND, sitIdlePose(0)),
  loaf_head_track: () => ({ name: "loaf_head_track", view: "side", loop: false, track: { ...TRACK, back: TRACK.levels },
    frames: Array.from({ length: 2 * TRACK.levels }, (_, i) => ({ pose: loafTrackPose(i), ms: 100, ax: GROUND_POINT[0], ay: GROUND_POINT[1], dx: 0 })) }),
  stand_to_eat: () => procFrames({ name: "stand_to_eat", loop: false, duration: TO_BOWL_T, fps: 10, fn: toBowlPose(EAT_BASE) }),
  eat: () => procFrames({ name: "eat", loop: true, duration: EAT_T, fps: 10, fn: eatPose }),
  eat_to_stand: () => procFrames({ name: "eat_to_stand", loop: false, duration: TO_BOWL_T, fps: 10, fn: (t) => toBowlPose(EAT_BASE)(TO_BOWL_T - t) }),
  stand_to_drink: () => procFrames({ name: "stand_to_drink", loop: false, duration: TO_BOWL_T, fps: 10, fn: toBowlPose(DRINK_BASE) }),
  drink: () => procFrames({ name: "drink", loop: true, duration: DRINK_T, fps: 12, fn: drinkPose }),
  drink_to_stand: () => procFrames({ name: "drink_to_stand", loop: false, duration: TO_BOWL_T, fps: 10, fn: (t) => toBowlPose(DRINK_BASE)(TO_BOWL_T - t) }),
  sit_wait_bowl: () => procFrames({ name: "sit_wait_bowl", loop: false, duration: WAIT_T, fps: 10, fn: sitWaitPose }),
  drag_scruff: () => ({ name: "drag_scruff", view: "side", loop: true, nape: SCRUFF.nape,
    lean: { loop: SCRUFF.loop, step: SCRUFF.step, order: SCRUFF.order }, frames: scruffFrames() }),
  litter_in: () => worldAnim("litter_in", LIN.T, LITTER.fps, litterInWorld, linWin, standIdlePose(0), SQUAT),
  litter_squat: () => procFrames({ name: "litter_squat", loop: true, duration: SQUAT_T, fps: 10, fn: squatPose }),
  litter_cover: () => procFrames({ name: "litter_cover", loop: false, duration: COVER.T, fps: LITTER.fps, fn: coverPose }),
  litter_out: () => worldAnim("litter_out", LOUT.T, LITTER.fps, loutWalk, loutWin, BOX_STAND, standIdlePose(0)),
  litter_hooded_in: () => hoodAnim("litter_hooded_in", HIN.T, hoodInPose, hinWin),
  litter_hooded_out: () => hoodAnim("litter_hooded_out", HOUT.T, hoodOutPose, houtWin),
  scruff_land: () => worldAnim("scruff_land", SCRUFF_LAND.T, SCRUFF_LAND.fps, scruffLandWorld, scruffLandWin, scruffPose(0, 0), standIdlePose(0)),
  run: () => runFrames("run", RUN.N, (f) => f),
  run_hop: () => runFrames("run_hop", HOP.N, hopPhi, hopLift),
  walk_to_run: () => procFrames({ name: "walk_to_run", loop: false, duration: W2R_N / RUN.fps, fps: RUN.fps,
    fn: (t) => w2r(Math.round(t * RUN.fps)), dx: (i) => W2R_DX[i] ?? 0 }),
  run_to_walk: () => procFrames({ name: "run_to_walk", loop: false, duration: R2W_N / RUN.fps, fps: RUN.fps,
    fn: (t) => r2w(Math.round(t * RUN.fps)), dx: (i) => R2W_DX[i] ?? 0 }),
  sit_to_pet: () => procFrames({ name: "sit_to_pet", loop: false, duration: PET.inT, fps: PET.fps, fn: sitToPetPose }),
  pet_purr: () => procFrames({ name: "pet_purr", loop: true, duration: PET.T, fps: PET.fps, fn: petPurrPose }),
  pet_to_sit: () => procFrames({ name: "pet_to_sit", loop: false, duration: PET.inT, fps: PET.fps, fn: (t) => sitToPetPose(PET.inT - t) }),
  head_rub: () => procFrames({ name: "head_rub", loop: false, duration: HR.T, fps: HR.fps, fn: headRubPose }),
};
