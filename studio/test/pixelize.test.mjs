import { test } from "node:test";
import assert from "node:assert/strict";
import { pixelize } from "../js/pixelize.js";

// Tuvali taklit eden düz görüntü: {width, height, data: RGBA}.
function img(w, h) {
  return { width: w, height: h, data: new Uint8ClampedArray(w * h * 4) };
}
function fillCircle(im, cx, cy, r, rgb, alpha = 255) {
  for (let y = 0; y < im.height; y++)
    for (let x = 0; x < im.width; x++) {
      const d = Math.hypot(x + 0.5 - cx, y + 0.5 - cy);
      if (d <= r) {
        const i = (y * im.width + x) * 4;
        im.data[i] = rgb[0]; im.data[i + 1] = rgb[1]; im.data[i + 2] = rgb[2];
        im.data[i + 3] = d > r - 2 ? 120 : alpha; // yumuşak kenar (yarı saydam)
      }
    }
}

const palette = {
  colors: [[240, 228, 210], [200, 186, 170], [120, 126, 150], [90, 96, 120]],
  outline: [[40, 34, 44], [34, 38, 58]],
};

function source() {
  const s = img(160, 160); // 8× büyük tuval → 20×20
  fillCircle(s, 80, 80, 50, [230, 220, 205]);
  fillCircle(s, 70, 70, 14, [110, 120, 145]);
  return s;
}

const opts = { w: 20, h: 20, outline: true, dither: true };

test("alpha_is_binary", () => {
  const out = pixelize(source(), palette, opts);
  assert.equal(out.width, 20); assert.equal(out.height, 20);
  for (let i = 3; i < out.data.length; i += 4) assert.ok(out.data[i] === 0 || out.data[i] === 255);
});

test("colors_subset_of_palette", () => {
  const out = pixelize(source(), palette, opts);
  const allowed = new Set([...palette.colors, ...palette.outline].map((c) => c.join(",")));
  for (let i = 0; i < out.data.length; i += 4) {
    if (out.data[i + 3] === 0) continue;
    const c = `${out.data[i]},${out.data[i + 1]},${out.data[i + 2]}`;
    assert.ok(allowed.has(c), `palet dışı renk ${c}`);
  }
});

test("outline_closes_shape", () => {
  const out = pixelize(source(), palette, opts);
  const W = out.width, H = out.height;
  const outl = new Set(palette.outline.map((c) => c.join(",")));
  const at = (x, y) => {
    if (x < 0 || y < 0 || x >= W || y >= H) return null;
    const i = (y * W + x) * 4;
    if (out.data[i + 3] === 0) return null;
    return `${out.data[i]},${out.data[i + 1]},${out.data[i + 2]}`;
  };
  let interior = 0;
  for (let y = 0; y < H; y++)
    for (let x = 0; x < W; x++) {
      const c = at(x, y);
      if (c === null || outl.has(c)) continue;
      interior++;
      // İç (çizgi olmayan) pikselin 4 komşusundan hiçbiri saydam olamaz: şekil çizgiyle kapalı.
      for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]])
        assert.notEqual(at(x + dx, y + dy), null, `(${x},${y}) kenarı açık`);
    }
  assert.ok(interior > 50);
});

test("empty_source_stays_empty", () => {
  const out = pixelize(img(160, 160), palette, opts);
  for (let i = 3; i < out.data.length; i += 4) assert.equal(out.data[i], 0);
});
