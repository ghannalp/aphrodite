// Afrodit paleti (mavi nokta / blue point Scottish Fold).
// Kullanıcı geri bildirimiyle değişir. Çizim kodu renkleri buradan adla alır (C.cream2 gibi);
// piksele indirme aşaması da yalnızca bu listedeki renkleri kullanır.

const hex = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];

export const C = {
  // gövde: açık sıcak gri-bej (fotoğraflarda ışığa göre kremden mavimsi griye kayıyor; ortası seçildi)
  cream0: "#F7F3EE",
  cream1: "#ECE5DC",
  cream2: "#DCD3C8",
  cream3: "#C6BCB1",
  cream4: "#A99F97",
  // krem → mavi geçiş (colorpoint)
  mist1: "#D2CDCB",
  mist2: "#B8B5BA",
  // mavi-gri nokta tonları
  blue1: "#A4A6B3",
  blue2: "#888B9C",
  blue3: "#6F7286",
  blue4: "#585B6E",
  blue5: "#424557",
  // göz: soluk altın-amber (fotoğraflarda sarı-yeşilimsi amber)
  eye0: "#EDDC8E",
  eye1: "#CDAE58",
  eye2: "#94793A",
  pupil: "#1C1820",
  shine: "#FFFFFF",
  // burun derisi (koyu mavi-gri), ağız içi, dil, pati yastığı
  nose: "#5D5868",
  noseD: "#3A3644",
  mouth: "#7A3A4A",
  tongue: "#E59AA3",
  tongue2: "#C87482",
  pad: "#9E8B98",
  // dış çizgi: sıcak (krem kenarlar) ve soğuk (mavi kenarlar)
  lineWarm: "#3B3236",
  lineCool: "#2C2E3E",
};

/** İç çizgiler için "bir ton koyusu" eşlemesi (çizgi altındaki rengin koyulaştırılmışı). */
export const DARKER = {
  cream0: "cream2", cream1: "cream3", cream2: "cream3", cream3: "cream4", cream4: "blue3",
  mist1: "mist2", mist2: "blue2", blue1: "blue2", blue2: "blue3", blue3: "blue4", blue4: "blue5", blue5: "noseD",
  eye0: "eye1", eye1: "eye2", eye2: "pupil", nose: "noseD", noseD: "pupil", pad: "blue3", tongue: "tongue2", tongue2: "mouth",
  mouth: "pupil", shine: "cream1", pupil: "pupil",
};

const FILL_NAMES = Object.keys(C).filter((k) => !k.startsWith("line"));

export const PALETTE = {
  colors: FILL_NAMES.map((k) => hex(C[k])),
  outline: [hex(C.lineWarm), hex(C.lineCool)],
};

export const rgb = (name) => hex(C[name]);

const HEX = (h) => h.toUpperCase();
const BY_RGB = new Map(Object.entries(C).map(([k, v]) => [hex(v).join(","), k]));
/** rgb dizisinin palet adı (yoksa null). */
export const nameOf = (r, g, b) => BY_RGB.get(`${r},${g},${b}`) ?? null;
void HEX;
