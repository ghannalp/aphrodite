// Temel pozlar (yandan, sağa bakar). Birim: kare pikseli; zemin y = 109.
// x, y   : kalça ekleminin konumu
// angles : spine (omurga eğimi), chest (göğüs düzeltmesi), neck, head (mutlak), tail0 (mutlak) + tail1..5 (kıvrım),
//          earN / earF (kulak kıpırtısı)
// legs   : fn/ff (ön yakın/uzak), hn/hf (arka yakın/uzak): paw = patinin yere değdiği nokta, hock = topuk açısı,
//          state = pati durumu, pawAng = pati eğimi
// face   : eyeOpen 0..1, mouth 0..1, tongue 0..1 · breath 0..1 · body.fat (loaf'ta göbek yayılması)
// tailFront: kuyruk bacakların önünde mi (oturuşta/loaf'ta patilerin önüne dolanır)
import { GROUND } from "./rig_side.js";

const G = GROUND - 0.5; // patiler zemine tam bassın

// Ayakta: yandan duran kedi referansından ÖLÇÜLEREK kuruldu (studio/local/referans-olcumleri.md).
// Birim L = sağrı→göğüs önü = 65,7 px (ref 179 px, ölçek 0,367; kalın kuyruk kareye sığsın diye her şey +2 px sağda). Scottish Fold düzeltmesi: bacaklar ~%7 kısa
// (gövde 2 px aşağı), kalınlık +%12. Kafa ve kuyruk kalınlığı Afrodit'in (fotoğraflar).
//   sağrı (12; 71,7) · göğüs önü (77,7; 71,7) · sırt y 61,5 · karın y 85,7
//   omuz (74,4; 74,3) → dirsek (64,9; 86,4) → bilek (67,1; 102) → ön pati (70,7; 108,5)
//   kalça (19,3; 71,7) → diz (26; 88,6) → topuk (13,5; 95,6) → heel (15,7; 106,7) → arka pati (18,1; 108,5)
// legX: bacak boy payları (f1/f2 ön kol/önkol, h1/h2 uyluk/incik, m taban); shifts: eklemlerin ölçülen yerleri.
export const stand = {
  x: 30.5, y: 74, rot: 0,
  angles: { spine: 0, chest: 0, neck: -2, head: 0, tail0: -116, tail1: 4, tail2: 14, tail3: 18, tail4: 30, tail5: 34, earN: 0, earF: 0 },
  shifts: {
    chest: [12, 0], head: [-2.5, 0],
    shoulder_n: [7.9, -4.7], shoulder_f: [6.2, -4.2],
    hip_n: [-7.2, -4.3], hip_f: [-4.8, -4.6],
    tail0: [0, -5.5], tail1: [1.8, 0], tail2: [1.8, 0], tail3: [1.8, 0], tail4: [1.8, 0], tail5: [1.8, 0],
  },
  legs: {
    fn: { paw: [72.7, G], state: "stand", wristAt: [-3.65, -6.5] },
    ff: { paw: [66.5, G - 1], state: "stand", wristAt: [-3.65, -6.5] },
    hn: { paw: [20.1, G], hock: 11.3, state: "stand" },
    hf: { paw: [27, G - 1], hock: 11.3, state: "stand" },
  },
  legX: { f1: 3.92, f2: 4.2, h1: 7.57, h2: 3.83, m: 3.78 },
  foreW: [1.25, 1.3, 1.15],
  foreBack: [4.5, 2.6, 0.2],
  face: { eyeOpen: 1, mouth: 0, tongue: 0 },
  breath: 0, body: { sy: 0.76, tuck: 3.5, fat: -1.4, front: 3 }, tailFront: false,
};

export const sit = {
  x: 42, y: 95, rot: 0,
  angles: { hips: -25, spine: -25, chest: 40, neck: 8, head: 0, tail0: 4, tail1: 0, tail2: 0, tail3: -4, tail4: -16, tail5: -22, earN: 0, earF: 0 },
  legs: {
    fn: { paw: [64, G], state: "sit" },
    ff: { paw: [59, G - 1], state: "sit" },
    hn: { paw: [55, G], hock: 84, state: "sit" },
    hf: { paw: [58, G - 1], hock: 84, state: "sit" },
  },
  face: { eyeOpen: 1, mouth: 0, tongue: 0 },
  breath: 0, body: { fat: 0 }, tailFront: true, shifts: { tail0: [0, 8], shoulder_n: [0, 6], shoulder_f: [0, 5] },
};

export const loaf = {
  x: 40, y: 95, rot: 0,
  angles: { hips: 6, spine: -10, chest: 4, neck: 25, head: 0, tail0: 95, tail1: -30, tail2: -55, tail3: -10, tail4: -8, tail5: -14, earN: 0, earF: 0 },
  legs: {
    fn: { paw: [74, G], state: "curl" },
    ff: { paw: [70, G - 1], state: "curl" },
    hn: { paw: [50, G], hock: 86, state: "sit" },
    hf: { paw: [54, G - 1], hock: 86, state: "sit" },
  },
  face: { eyeOpen: 1, mouth: 0, tongue: 0 },
  breath: 0, body: { fat: 2 }, tailFront: true, shifts: { tail0: [1, 7] },
};

export const sleep = {
  ...structuredClone(loaf),
  legs: { ...structuredClone(loaf.legs), fn: { paw: [86, G], state: "curl", pawAng: 10 }, ff: { paw: [80, G - 1], state: "curl" } },
  angles: { ...loaf.angles, neck: 45, head: 14, earN: 4, earF: 4 },
  face: { eyeOpen: 0, mouth: 0, tongue: 0 },
  y: 97,
};

export const POSES = { ayakta: stand, oturma: sit, loaf, uyku: sleep };

// İnceleme için yüz ve pati durumları (oturma pozundan türetilir).
const withFace = (face) => ({ ...structuredClone(sit), face: { ...sit.face, ...face } });
const lift = structuredClone(sit);
lift.legs.fn = { paw: [76, 88], state: "lift", pawAng: -70 };
lift.angles.neck = 14;
const curl = structuredClone(loaf);

export const REVIEW = {
  "yuz-acik": withFace({ eyeOpen: 1 }),
  "yuz-yarim": withFace({ eyeOpen: 0.5 }),
  "yuz-kapali": withFace({ eyeOpen: 0 }),
  "yuz-esneme": { ...withFace({ eyeOpen: 0.4, mouth: 1 }), angles: { ...sit.angles, head: -14 } },
  "yuz-dil": withFace({ eyeOpen: 0.5, tongue: 1 }),
  "pati-kalkik": lift,
  "pati-kivrik-loaf": curl,
};
