// Adım 2 sınama parçası: tek bir kemik zinciri (kuyruk taslağı). Altyapının uçtan uca çalıştığını gösterir.
import { createRig } from "./rig.js";
import { apply } from "./geom.js";
import { C } from "./palette.js";
import { tubeOutline, fluffOutline, polyPath, linGrad } from "./draw.js";
import { sampleFrames } from "./anim.js";

const N = 6;
const bones = [{ name: "t0", parent: null, x: 0, y: 0, len: 9, angle: -80 }];
for (let i = 1; i < N; i++) bones.push({ name: `t${i}`, parent: `t${i - 1}`, x: 9, y: 0, len: 9, angle: 12 });

const rig = createRig(bones);

function draw(ctx, { draw: world }) {
  const center = [];
  for (let i = 0; i < N; i++) center.push(apply(world.get(`t${i}`), [0, 0]));
  center.push(apply(world.get(`t${N - 1}`), [9, 0]));
  const radii = center.map((_, i) => 5.5 + Math.sin((i / center.length) * Math.PI) * 2);
  const outline = tubeOutline(center, radii);
  const fluffy = fluffOutline(outline, [{ from: 0, to: 1, amp: 1.1, n: 16 }], { steps: 3, seed: 7 });
  // taban (kök) düz kalsın diye zemin çubuğu
  ctx.fillStyle = C.cream3;
  ctx.fillRect(40, 100, 32, 9);
  ctx.beginPath();
  polyPath(ctx, fluffy);
  const tip = center[center.length - 1], base = center[0];
  ctx.fillStyle = linGrad(ctx, base[0], base[1], tip[0], tip[1], [[0, C.cream1], [0.35, C.mist1], [0.6, C.blue2], [1, C.blue4]]);
  ctx.fill();
}

export const model = { rig, draw };

const pose = (a) => ({ x: 56, y: 100, angles: Object.fromEntries(Array.from({ length: N }, (_, i) => [`t${i}`, a * (0.4 + i * 0.25)])) });

export const anims = {
  test_tail: () =>
    sampleFrames({
      name: "test_tail", loop: true, fps: 12, ground: [56, 109],
      keys: [{ t: 0, pose: pose(-6) }, { t: 1.2, pose: pose(8) }, { t: 2.4, pose: pose(-6) }],
    }),
};

export const poses = { kuyruk: pose(0) };
