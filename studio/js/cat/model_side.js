// Afrodit yandan model: parçaları doğru sırayla çizer; iç çizgileri ve yüzü piksel katmanında ekler.
import { rig, GROUND } from "./rig_side.js";
import * as body from "./parts/body.js";
import * as chest from "./parts/chest.js";
import * as foreleg from "./parts/foreleg.js";
import * as hindleg from "./parts/hindleg.js";
import * as tail from "./parts/tail.js";
import * as head from "./parts/head.js";
import * as ears from "./parts/ears.js";
import * as face from "./parts/face.js";
import { POSES, REVIEW } from "./poses_side.js";
import { anims as ANIMS } from "./anims_side.js";
import { newLayers, applyLayers } from "../lines.js";

/**
 * pose.squash {cx, sx, hx?, headTo?, headW?, headDy?}: gövde yatayda x = cx çevresinde sx kadar sıkışır (dönüşte kısalma;
 * sx < 0 → ayna). Kafa sıkışmaz, yalnız yeri taşınır (hx çarpanıyla; yoksa sx; headTo verilirse headW oranında o
 * x'e çekilir; headDy kafayı dikeyde kaydırır); yönünü face.view (izleyiciye dönme) ve face.flip (ayna) verir.
 */
function squashWorld(w, sq) {
  if (!sq) return w;
  const out = {};
  for (const k of ["draw", "joint"]) {
    out[k] = new Map(w[k]);
    const h = out[k].get("head");
    let x = sq.cx + (h[4] - sq.cx) * (sq.hx ?? sq.sx);
    if (sq.headTo != null) x += (sq.headTo - x) * (sq.headW ?? 1);
    out[k].set("head", [h[0], h[1], h[2], h[3], x, h[5] + (sq.headDy ?? 0)]);
  }
  return out;
}
const squashPts = (pts, sq) => pts.map(([x, y]) => [sq.cx + (x - sq.cx) * sq.sx, y]);

function draw(ctx, w, pose) {
  const S = { world: w.draw, joint: w.joint, pose, layers: newLayers() };
  const sq = pose.squash && !pose.pawsOverTail ? pose.squash : null;
  ctx.save();
  // zemin: kedi y = GROUND çizgisinin altına taşmaz (dış çizgi o satıra oturur)
  ctx.beginPath();
  ctx.rect(0, 0, 112, GROUND);
  ctx.clip();
  if (sq) { ctx.save(); ctx.translate(sq.cx, 0); ctx.scale(sq.sx, 1); ctx.translate(-sq.cx, 0); }
  hindleg.draw(ctx, S, "f");
  foreleg.draw(ctx, S, "f");
  if (!pose.tailFront) tail.draw(ctx, S);
  body.draw(ctx, S);
  hindleg.draw(ctx, S, "n");
  // pawsOverTail: kuyruk önden dolanırken ön patiler kuyruğun üstünde (izleyiciye doğru) görünür
  if (pose.tailFront && pose.pawsOverTail) tail.draw(ctx, S);
  foreleg.draw(ctx, S, "n");
  chest.draw(ctx, S);
  if (pose.tailFront && !pose.pawsOverTail) tail.draw(ctx, S);
  if (sq) {
    ctx.restore();
    for (const it of S.layers) { if (it.fill) it.fill = squashPts(it.fill, sq); if (it.line) it.line = squashPts(it.line, sq); }
    const sw = squashWorld(w, sq);
    S.world = sw.draw; S.joint = sw.joint;
  }
  head.draw(ctx, S);
  ears.draw(ctx, S);
  // pawsOverTail pozlarında (kıvrık uyku) ön patiler en önde: çenenin önünde, izleyiciye doğru
  if (pose.pawsOverTail) { foreleg.drawPaw(ctx, S, "f"); foreleg.drawPaw(ctx, S, "n"); }
  ctx.restore();
  return S.layers;
}

function overlay(img, w, pose, layers) {
  if (layers) applyLayers(img, layers);
  face.overlay(img, { world: squashWorld(w, pose.squash).draw, pose });
}

/** Yalnızca kafa (tepsi simgesi için): kafa + kulaklar + yüz katmanı. */
function drawHeadOnly(ctx, w, pose) {
  const S = { world: w.draw, joint: w.joint, pose, layers: newLayers() };
  head.draw(ctx, S);
  ears.draw(ctx, S);
  return S.layers;
}
export const headModel = { rig, draw: drawHeadOnly, overlay };

export const label = "Afrodit (yandan)";
export const model = { rig, draw, overlay };
export const poses = POSES;
export const review = REVIEW;
export const anims = ANIMS;
