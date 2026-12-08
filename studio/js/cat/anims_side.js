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
// Yön değiştirme (turn, 1,1 sn): kedi olduğu yerde döner. Gövde yatayda kısalır (izleyiciye doğru dönüyor), kafa
// izleyiciye döner; tam karşıdan bakarken çizim aynalanır (önden yüz simetrik, dikiş görünmez), sonra gövde ters
// yönde uzar, kafa yeni yöne döner. Son kare ayakta pozun AYNASI (zemin noktası çevresinde: uygulama sonraki
// animasyonları aynalı oynatır). Ayaklar küçük adımlarla döner; kuyruk dönüşte dikleşir.
const TURN_T = 1.1;
const TURN_MIN = 0.42;                                  // en kısa an: gövde boyunun ~%42'si (önden kedi genişliği)
const TURN_CX = GROUND_POINT[0] + 0.5;                  // sıkışma ekseni (x → 97 − x ile aynı eksen)
const TURN_MIRROR = 2 * GROUND_POINT[0];                // piksel aynası: sütun i ← 96 − i (uygulamanın aynası)
function turnPose(t) {
  const u = clamp01(t / TURN_T);
  const p = structuredClone(stand);
  if (u >= 1) { p.pixMirror = TURN_MIRROR; return p; }
  if (u <= 0) return p;
  const first = u < 0.5;
  const k = first ? easeInOut(u * 2) : 1 - easeInOut((u - 0.5) * 2);    // 0 → 1 (orta) → 0
  const sx = 1 - (1 - TURN_MIN) * k;
  // kafa ve kuyruk dibi ortaya kayar (tam karşıdan bakarken kafa gövdenin ortasında, kuyruk arkada ortada dik):
  // ayna anında bir yandan öbür yana sıçramasınlar
  const hx = sx * (1 - k);
  p.squash = { cx: TURN_CX, sx, hx };
  // ikinci yarı: aynı poz, kare piksel düzeyinde aynalı (uygulamanın aynasıyla aynı → son kare = aynalı stand_idle)
  if (!first) p.pixMirror = TURN_MIRROR;
  const tailBase = stand.x - 14 + (stand.shifts.tail0?.[0] ?? 0);
  p.shifts.tail0 = [(stand.shifts.tail0?.[0] ?? 0) + (TURN_CX - tailBase) * k, stand.shifts.tail0?.[1] ?? 0];
  p.tailW = Math.pow(sx, -0.8);
  p.face = { ...p.face, view: k };
  // sıkışınca bacak/kuyruk incelmesin: kalınlık çarpanı sıkışmayı telafi eder
  p.legW = 1 / Math.sqrt(sx);
  p.foreW = p.foreW.map((v) => v / Math.sqrt(sx));
  p.thigh = 1 / Math.sqrt(sx);
  // kafa hafif kalkar, kuyruk dikleşir (dönüşte arkada yukarı)
  p.angles.neck -= 4 * k;
  p.angles.tail0 += 26 * k;
  for (const j of [3, 4, 5]) p.angles[`tail${j}`] *= 1 - 0.6 * k;
  // adım: önce yakın ön, sonra yakın arka pati kalkar
  const fl = Math.sin(Math.PI * clamp01((u - 0.12) / 0.4)), hl = Math.sin(Math.PI * clamp01((u - 0.45) / 0.4));
  p.legs.fn.paw = [p.legs.fn.paw[0], p.legs.fn.paw[1] - 2.4 * fl];
  p.legs.fn.pawAng = 28 * fl;
  p.legs.hn.paw = [p.legs.hn.paw[0], p.legs.hn.paw[1] - 2 * hl];
  p.legs.hn.pawAng = 16 * hl;
  return p;
}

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
  // aşağıdaki henüz taslak (2. grupta)
  loaf_idle: breathe("loaf_idle", loaf, 3),
};
