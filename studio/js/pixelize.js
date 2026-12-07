// Büyük tuvalde çizilen görüntüyü küçük (ör. 112×112) piksel sanata indirir:
//   1) alan ortalaması (her çıktı pikseli = kaynaktaki karesinin ortalaması, alfa ağırlıklı)
//   2) alfa eşiği → 0 ya da 255 (yarı saydamlık yok)
//   3) palete en yakın renk; istenirse sıralı (Bayer) dither — yalnızca birbirine yakın tonlar arasında
//   4) koyu dış çizgi: şeklin dışındaki 1 piksellik halka, komşu rengine göre sıcak/soğuk çizgi rengi
//
// Kaynak: tuval (getContext olan) ya da {width, height, data} düz görüntü. Dönüş: {width, height, data}.

const BAYER4 = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map((v) => (v + 0.5) / 16);

function sourceData(src) {
  if (src && typeof src.getContext === "function") {
    return src.getContext("2d").getImageData(0, 0, src.width, src.height);
  }
  return src;
}

// Algısal yakınlık için ağırlıklı RGB uzaklığı ("redmean").
function dist2(r1, g1, b1, r2, g2, b2) {
  const rm = (r1 + r2) / 2;
  const dr = r1 - r2, dg = g1 - g2, db = b1 - b2;
  return (2 + rm / 256) * dr * dr + 4 * dg * dg + (2 + (255 - rm) / 256) * db * db;
}

function nearestTwo(colors, r, g, b) {
  let i1 = 0, i2 = 0, d1 = Infinity, d2 = Infinity;
  for (let i = 0; i < colors.length; i++) {
    const c = colors[i];
    const d = dist2(r, g, b, c[0], c[1], c[2]);
    if (d < d1) { d2 = d1; i2 = i1; d1 = d; i1 = i; }
    else if (d < d2) { d2 = d; i2 = i; }
  }
  return [i1, i2];
}

/**
 * opts: {w, h, outline=true, dither=false, alphaThreshold=0.5, ditherMaxDist=70, ditherDeadZone=0.18}
 */
export function pixelize(src, palette, opts = {}) {
  const { w = 112, h = 112, outline = true, dither = false } = opts;
  const alphaThreshold = opts.alphaThreshold ?? 0.5;
  const ditherMaxDist = opts.ditherMaxDist ?? 70;
  const dead = opts.ditherDeadZone ?? 0.3;
  const S = sourceData(src);
  const sw = S.width, sh = S.height, sd = S.data;
  const out = new Uint8ClampedArray(w * h * 4);
  const colors = palette.quant || palette.colors;

  for (let y = 0; y < h; y++) {
    const y0 = Math.floor((y * sh) / h), y1 = Math.max(y0 + 1, Math.floor(((y + 1) * sh) / h));
    for (let x = 0; x < w; x++) {
      const x0 = Math.floor((x * sw) / w), x1 = Math.max(x0 + 1, Math.floor(((x + 1) * sw) / w));
      let sa = 0, sr = 0, sg = 0, sb = 0;
      for (let yy = y0; yy < y1; yy++) {
        let i = (yy * sw + x0) * 4;
        for (let xx = x0; xx < x1; xx++, i += 4) {
          const a = sd[i + 3];
          if (!a) continue;
          sa += a; sr += sd[i] * a; sg += sd[i + 1] * a; sb += sd[i + 2] * a;
        }
      }
      const n = (x1 - x0) * (y1 - y0);
      if (sa / (255 * n) < alphaThreshold) continue;
      const r = sr / sa, g = sg / sa, b = sb / sa;
      const [i1, i2] = nearestTwo(colors, r, g, b);
      let pick = i1;
      if (dither && i1 !== i2) {
        const c1 = colors[i1], c2 = colors[i2];
        const between = Math.sqrt(dist2(c1[0], c1[1], c1[2], c2[0], c2[1], c2[2]));
        if (between < ditherMaxDist * 3) {
          // Rengin c1→c2 doğrusu üzerindeki konumu (0 = c1, 0.5 = tam orta).
          const vx = c2[0] - c1[0], vy = c2[1] - c1[1], vz = c2[2] - c1[2];
          const t = ((r - c1[0]) * vx + (g - c1[1]) * vy + (b - c1[2]) * vz) / (vx * vx + vy * vy + vz * vz);
          const mixAmt = Math.max(0, Math.min(0.5, ((t - dead) / (0.5 - dead)) * 0.5));
          if (BAYER4[(y & 3) * 4 + (x & 3)] < mixAmt) pick = i2;
        }
      }
      const c = colors[pick];
      const o = (y * w + x) * 4;
      out[o] = c[0]; out[o + 1] = c[1]; out[o + 2] = c[2]; out[o + 3] = 255;
    }
  }

  if (outline && palette.outline?.length) addOutline(out, w, h, palette.outline);
  return { width: w, height: h, data: out };
}

/** Şeklin dışına 1 piksellik koyu halka ekler (4-komşuluk). Rengi, komşuların koyulaştırılmış ortalamasına en yakın çizgi rengi. */
export function addOutline(data, w, h, outlineColors) {
  const filled = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) filled[i] = data[i * 4 + 3] ? 1 : 0;
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const i = y * w + x;
      if (filled[i]) continue;
      let n = 0, r = 0, g = 0, b = 0;
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const xx = x + dx, yy = y + dy;
        if (xx < 0 || yy < 0 || xx >= w || yy >= h) continue;
        const j = yy * w + xx;
        if (!filled[j]) continue;
        n++; r += data[j * 4]; g += data[j * 4 + 1]; b += data[j * 4 + 2];
      }
      if (!n) continue;
      // Sıcaklık: kırmızı-mavi farkına göre sıcak/soğuk çizgi seç.
      const warm = r / n - b / n;
      let best = 0, bd = Infinity;
      for (let k = 0; k < outlineColors.length; k++) {
        const c = outlineColors[k];
        const d = Math.abs((c[0] - c[2]) * 3 - warm);
        if (d < bd) { bd = d; best = k; }
      }
      const c = outlineColors[best];
      data[i * 4] = c[0]; data[i * 4 + 1] = c[1]; data[i * 4 + 2] = c[2]; data[i * 4 + 3] = 255;
    }
}
