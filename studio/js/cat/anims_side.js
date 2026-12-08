// v1 animasyonları (yandan). Pozlar poses_side.js'te (kullanıcı onaylı, 2026-12-07).
// Kurallar: boşta döngüler sakin (nefes 1 px, kuyruk/kulak yavaş ve seyrek); her döngünün ilk karesi temel poz
// (geçişler buna bağlanır); yürümede ayak kaymaz (yerdeki pati karede tam dx kadar geri gider).
import { sampleFrames, procFrames, GROUND_POINT } from "../anim.js";
import { stand, sit, loaf, sleep, sleepCurl, sleepSide } from "./poses_side.js";
import { mergePose, easeInOut, easeInOutSoft, lerpPose, linear } from "../pose.js";
import { GROUND } from "./rig_side.js";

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
// Yön değiştirme (turn, 1,6 sn). Kullanıcı geri bildirimi (2026-12-09): eski dönüş "kendi ekseninde dönen 3B cisim"
// gibiydi (tüm gövde ortadan simetrik kısalıyordu). Gerçek kedi yerinde dönmez, U çizerek döner:
//   1. yarı: kafa önden gider (önce izleyiciye döner), ön gövde sağrı çevresinde kısalır (gövde U'ya kıvrılır), ön
//      patiler iki adımda geriye, gövdenin altına basar; arka patiler küçük bir kıpırdanma yapar. Kuyruk geç kalkar.
//   2. yarı: kare aynalı çizilir (uygulamanın aynası; son kare birebir aynalı ayakta). Kafa yeni yöne erken döner,
//      arka gövde göğüs çevresinde uzar (arka taraf dolanır), arka patiler iki adımda yeni yerine basar.
// Değişim anında (u = 0,5) kafa tam karşıdan bakar ve gövdenin ortasında öndedir; patiler iki yarıda aynı x'lerde
// (aynalı) durur, kuyruk dibi ortada ve dik → dikiş göze batmaz. Yerdeki pati ekranda kaymaz (yalnız kalkıkken
// yer değiştirir; gövde kısalırken altındaki bacak eğilir).
const TURN_T = 1.6;
const TURN_SMIN = 0.42;                                // en kıvrık an: gövde boyunun %42si (kafa gövdeyi örtsün)
const TURN_PA = 24, TURN_PB = 78;                      // 1. yarı sağrı, 2. yarı göğüs çevresinde (aralıklar aynalı tutsun)
const TURN_AX = 97;                                    // sürekli ayna: x → 97 − x (sütun i ← 96 − i)
const TURN_MIRROR = 2 * GROUND_POINT[0];               // piksel aynası: sütun i ← 96 − i (uygulamanın aynası)
const tph = (u, a, b) => easeInOut(clamp01((u - a) / (b - a)));
const turnSA = (u) => 1 - (1 - TURN_SMIN) * tph(u, 0.06, 0.48);
const turnSB = (u) => TURN_SMIN + (1 - TURN_SMIN) * tph(u, 0.52, 0.94);
const pawX = (leg) => stand.legs[leg].paw[0];
const natA = (leg, s) => TURN_PA + (pawX(leg) - TURN_PA) * s;   // gövdeyle birlikte kısalsa patinin ekrandaki yeri
const natB = (leg, s) => TURN_PB + (pawX(leg) - TURN_PB) * s;
const TURN_SW = TURN_PA + ((12 + 78) / 2 - TURN_PA) * TURN_SMIN; // değişim anında kafa ve kuyruk dibi: gövdenin ortası
// adım planı: bacak → [başlangıç x (ekran), [[başla u, bitir u, hedef x, yay px], ...]]
const TURN_PLAN_A = {
  fn: [pawX("fn"), [[0.06, 0.2, natA("fn", turnSA(0.28)), 3.2], [0.26, 0.42, natA("fn", TURN_SMIN), 3.2]]],
  ff: [pawX("ff"), [[0.16, 0.3, natA("ff", turnSA(0.38)), 3], [0.34, 0.48, natA("ff", TURN_SMIN), 3]]],
  hn: [pawX("hn"), [[0.2, 0.26, natA("hn", TURN_SMIN), 1.5]]],
  hf: [pawX("hf"), [[0.1, 0.18, natA("hf", TURN_SMIN), 1.5]]],
};
const endA = (leg) => TURN_PLAN_A[leg][1].at(-1)[2];
// 2. yarı (aynalı çizim): her bacak, 1. yarıda ekranda aynı yerde duran bacağın aynasından başlar
const TURN_PLAN_B = {
  hn: [TURN_AX - endA("fn"), [[0.52, 0.66, natB("hn", turnSB(0.74)), 2.6], [0.72, 0.86, pawX("hn"), 2.6]]],
  hf: [TURN_AX - endA("ff"), [[0.62, 0.76, natB("hf", turnSB(0.84)), 2.4], [0.82, 0.94, pawX("hf"), 2.4]]],
  fn: [TURN_AX - endA("hn"), [[0.66, 0.72, pawX("fn"), 1.5]]],
  ff: [TURN_AX - endA("hf"), [[0.86, 0.92, pawX("ff"), 1.5]]],
};
/** Adım planından patinin ekrandaki x'i ve kalkıklığı (0..1 yay, yay yüksekliği). */
function turnPaw([x, steps], u) {
  for (const [a, b, to, h] of steps) {
    if (u >= b) { x = to; continue; }
    if (u > a) { const v = (u - a) / (b - a); return [x + (to - x) * easeInOut(v), Math.sin(Math.PI * v), h]; }
    break;
  }
  return [x, 0, 0];
}
function turnPose(t) {
  const u = clamp01(t / TURN_T);
  const p = structuredClone(stand);
  if (u >= 1) { p.pixMirror = TURN_MIRROR; return p; }
  if (u <= 0) return p;
  const first = u < 0.5;
  const s = first ? turnSA(u) : turnSB(u);
  const pivot = first ? TURN_PA : TURN_PB;
  const k = (1 - s) / (1 - TURN_SMIN);                 // kıvrılma: 0 ayakta → 1 değişim anı
  // kafa önden gider: 1. yarıda gövdeden önce izleyiciye döner ve gövdenin ortasına gelir; 2. yarıda yeni yöne erken döner
  // (1. yarıda kafa göğsün önünde kalır, gövde kısaldıkça ortaya gelir: k² — erken kayarsa göğüs kafanın sağında sivrilir)
  const view = first ? tph(u, 0.02, 0.3) : 1 - tph(u, 0.5, 0.76);
  const headW = first ? k * k : 1 - tph(u, 0.5, 0.78);
  p.squash = { cx: pivot, sx: s, headTo: first ? TURN_SW : TURN_AX - TURN_SW, headW };
  if (!first) p.pixMirror = TURN_MIRROR;
  p.face = { ...p.face, view };
  // kafa dönerken hafif iner, gövde hafif çöker
  p.angles.neck += 5 * k;
  p.y += 0.8 * k;
  // kuyruk en son gelir: dibi gövdenin ortasına kayar ve dikleşir (değişim anında dik, iki yarıda aynı)
  const kt = first ? tph(u, 0.12, 0.48) : 1 - tph(u, 0.56, 0.94);
  const tailBase = stand.x - 14 + (stand.shifts.tail0?.[0] ?? 0);
  const tailTo = pivot + ((first ? TURN_SW : TURN_AX - TURN_SW) - pivot) / TURN_SMIN;
  p.shifts.tail0 = [(stand.shifts.tail0?.[0] ?? 0) + (tailTo - tailBase) * kt, stand.shifts.tail0?.[1] ?? 0];
  p.angles.tail0 += 26 * kt;
  for (const j of [3, 4, 5]) p.angles[`tail${j}`] *= 1 - 0.6 * kt;
  // sıkışınca bacak/kuyruk incelmesin
  p.tailW = Math.pow(s, -0.8);
  p.legW = 1 / Math.sqrt(s);
  p.foreW = p.foreW.map((v) => v / Math.sqrt(s));
  p.thigh = 1 / Math.sqrt(s);
  // patiler: ekrandaki yer plandan; poza sıkışma öncesi koordinata çevrilerek yazılır
  const plan = first ? TURN_PLAN_A : TURN_PLAN_B;
  for (const leg of ["fn", "ff", "hn", "hf"]) {
    const [x, lift, h] = turnPaw(plan[leg], u);
    const L = p.legs[leg];
    L.paw = [pivot + (x - pivot) / s, stand.legs[leg].paw[1] - h * lift];
    if (lift > 0) L.pawAng = (leg[0] === "f" ? 38 : 22) * lift;
  }
  return p;
}

// ---------------------------------------------------------------------------------------------
// DÖNÜŞ 3. TUR — önce ANAHTAR POZLAR (kullanıcı onayı bekliyor; onaydan sonra ara kareler bunlardan kurulur).
// Tam önden kare YOK: kafa yalnız profilde (face.flip ile omzun üstünden geriye bakar), yönü tek kez değişir ve
// ekranda hep sola ilerler. Gövde C gibi kıvrılır (kafa kalçanın yanına gelir), ön patiler çaprazlamadan yan adımla
// gelir, arka taraf sonra dolanır.
//   K0 ayakta (sağa) · K1 omzun üstünden geriye bakış · K2 C kıvrımı (kafa kalçanın üstünde, ön patiler gövde altında)
//   K3 aynalı çizim: ön taraf sola dönmüş, arka taraf sağda dolanıyor · K4 son arka adım · K5 aynalı ayakta
// Bacak x'leri EKRAN koordinatı; poza sıkışma öncesi koordinata çevrilip yazılır. B pozlarında (aynalı çizim) ekran
// x'i → model x'i: 97 − x.
function turnKey({ mir = false, s = 1, head = null, dy = 0, flip = false, neck = 0, y = 0, legs = {}, tail = [0, 0], tuck = [0, 0] }) {
  const p = structuredClone(stand);
  const pivot = mir ? TURN_PB : TURN_PA;
  const toModel = (x) => (mir ? TURN_AX - x : x);
  p.squash = { cx: pivot, sx: s, headDy: dy };
  if (head != null) { p.squash.headTo = toModel(head); p.squash.headW = 1; }
  if (mir) p.pixMirror = TURN_MIRROR;
  p.face = { ...p.face, view: 0, flip };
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
  for (const [leg, [x, lift = 0]] of Object.entries(legs)) {
    const L = p.legs[leg];
    L.paw = [pivot + (toModel(x) - pivot) / s, stand.legs[leg].paw[1] - lift];
    if (lift > 0) L.pawAng = leg[0] === "f" ? 30 : 18;
  }
  const [tdx, trise] = tail;
  p.shifts.tail0 = [(stand.shifts.tail0?.[0] ?? 0) + tdx, stand.shifts.tail0?.[1] ?? 0];
  p.angles.tail0 += trise;
  return p;
}
export const TURN_KEYS = [
  structuredClone(stand),
  turnKey({ s: 0.85, head: 64, dy: -1, flip: true, neck: 2, tuck: [-4, 3],
    legs: { fn: [65, 3], ff: [61], hn: [20.1], hf: [27] }, tail: [0, 6] }),
  turnKey({ s: 0.7, head: 38, dy: 7, flip: true, neck: 4, y: 1, tuck: [-8, 6],
    legs: { fn: [56], ff: [51], hn: [21], hf: [26] }, tail: [3, 6] }),
  turnKey({ mir: true, s: 0.7, head: 24, dy: 5, neck: 6, y: 1,
    legs: { fn: [24], ff: [29], hn: [56, 3], hf: [50] }, tail: [3, 6] }),
  turnKey({ mir: true, s: 0.85, head: 11, neck: 2,
    legs: { fn: [24.3], ff: [30.5], hn: [76.9], hf: [64, 2.5] }, tail: [0, 6] }),
  { ...structuredClone(stand), pixMirror: TURN_MIRROR },
];
const turnKeys = () => ({
  name: "turn_keys", view: "side", loop: false,
  frames: TURN_KEYS.map((pose) => ({ pose, ms: 700, ax: GROUND_POINT[0], ay: GROUND_POINT[1], dx: 0 })),
});

// ---------------------------------------------------------------------------------------------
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

const breathe = (name, base, period) => () =>
  sampleFrames({
    name, loop: true, fps: 12,
    keys: [
      { t: 0, pose: base },
      { t: period / 2, pose: mergePose(base, { breath: 1 }) },
      { t: period, pose: base },
    ],
  });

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
  turn: () => procFrames({ name: "turn", loop: false, duration: TURN_T, fps: 12, fn: turnPose }),
  turn_keys: turnKeys, // GEÇİCİ: yalnız stüdyoda anahtar poz şeridi (onaydan sonra kaldırılır, dışa aktarılmaz)
  // aşağıdaki henüz taslak (2. grupta)
  loaf_idle: breathe("loaf_idle", loaf, 3),
};
