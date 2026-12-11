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

import { ik2 } from "../js/geom.js";
test("two_bone_ik_reaches_target", () => {
  const { joint, end } = ik2([0, 0], [0, 10], 6, 6, 1);
  close(end[0], 0); close(end[1], 10);
  close(Math.hypot(joint[0], joint[1]), 6);
  close(Math.hypot(joint[0] - 0, joint[1] - 10), 6);
  // bend işareti dizin hangi yana kırılacağını seçer
  const other = ik2([0, 0], [0, 10], 6, 6, -1).joint;
  assert.ok(Math.sign(joint[0]) === -Math.sign(other[0]) && joint[0] !== 0);
  // erişilemeyen hedef: düz uzanır
  const far = ik2([0, 0], [0, 30], 6, 6, 1);
  close(far.end[1], 12);
});
