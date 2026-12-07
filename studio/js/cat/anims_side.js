// v1 animasyonları (Adım 4'te doldurulur). Şimdilik pozları incelemek için basit nefes döngüleri.
import { sampleFrames } from "../anim.js";
import { stand, sit, loaf, sleep } from "./poses_side.js";
import { mergePose } from "../pose.js";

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
  stand_idle: breathe("stand_idle", stand, 2.4),
  sit_idle: breathe("sit_idle", sit, 2.6),
  loaf_idle: breathe("loaf_idle", loaf, 3),
  sleep: breathe("sleep", sleep, 3.6),
};
