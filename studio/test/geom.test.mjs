import { test } from "node:test";
import assert from "node:assert/strict";
import { mul, translate, rotate, rotateAbout, apply, cubicPoint, deg } from "../js/geom.js";

const close = (a, b, eps = 1e-9) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);

test("compose_rotation_about_joint", () => {
  // Eklem (10, 0)'da, 5 birim uzunluğunda, +x yönünde duran kemik. 90° dönünce ucu (10, 5)'e gelmeli
  // (tuval koordinatı: y aşağı, pozitif açı saat yönü).
  const m = mul(translate(10, 0), rotate(deg(90)));
  const [x, y] = apply(m, [5, 0]);
  close(x, 10); close(y, 5);
  // rotateAbout aynı sonucu verir.
  const [x2, y2] = apply(rotateAbout(deg(90), 10, 0), [15, 0]);
  close(x2, 10); close(y2, 5);
});

test("cubic_bezier_endpoints", () => {
  const p = [[0, 0], [1, 2], [3, 2], [4, 0]];
  assert.deepEqual(cubicPoint(...p, 0), [0, 0]);
  assert.deepEqual(cubicPoint(...p, 1), [4, 0]);
  const mid = cubicPoint(...p, 0.5);
  close(mid[0], 2); close(mid[1], 1.5);
});
