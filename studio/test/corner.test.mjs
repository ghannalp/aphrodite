import { test } from "node:test";
import assert from "node:assert/strict";
import { limbAt, LIMB_R } from "../js/cat/corner.js";
import { tubeOutline } from "../js/draw.js";

// Kullanıcı geri bildirimi (2026-12-08): köşe oturuşu geçişinde "kolları incelip kalınlaşıyor". Bacaklar artık
// sabit yarıçaplı tüp: her ara karede kenarlar arası uzaklık 2r olmalı, bacak kopmadan (sıçramadan) dönmeli.
test("corner_limbs_keep_constant_thickness_through_transition", () => {
  const R = LIMB_R();
  for (const name of Object.keys(R)) {
    const r = R[name], n = r.length;
    let prev = null;
    for (let i = 0; i <= 50; i++) {
      const u = i / 50, c = limbAt(name, u).c.map(([x, hs]) => [-x, -hs]); // piksel yönü (aynalı, y aşağı)
      const o = tubeOutline(c, r);
      const left = o.slice(0, n), right = o.slice(n + 5, n + 5 + n).reverse();
      for (let k = 0; k < n; k++) {
        const w = Math.hypot(left[k][0] - right[k][0], left[k][1] - right[k][1]);
        assert.ok(Math.abs(w - 2 * r[k]) < 1e-6, `${name} u=${u} nokta ${k}: kalınlık ${w.toFixed(2)} ≠ ${2 * r[k]}`);
      }
      for (let k = 1; k < n; k++) {
        const L = Math.hypot(c[k][0] - c[k - 1][0], c[k][1] - c[k - 1][1]);
        assert.ok(L > 1, `${name} u=${u}: parça ${k} çöktü (${L.toFixed(2)})`);
      }
      if (prev) for (let k = 0; k < n; k++) {
        const d = Math.hypot(c[k][0] - prev[k][0], c[k][1] - prev[k][1]);
        assert.ok(d < 1.2, `${name} u=${u}: nokta ${k} karede ${d.toFixed(2)} px sıçradı`);
      }
      prev = c;
    }
  }
});
