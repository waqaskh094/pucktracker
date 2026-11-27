import { contestAt, holderAt, playersAt, puckAt } from "./frames.js";

const TEAM = { A: "#38bdf8", B: "#fb923c", ref: "#e5e7eb", "?": "#a3a3a3" };
const HOLDER = "#2563eb";

function ring(ctx, cx, cy, rx, ry, color, w, fill) {
  ctx.beginPath();
  ctx.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2);
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  ctx.lineWidth = w;
  ctx.strokeStyle = color;
  ctx.stroke();
}

/** Draw one frame. `on` = { players, puck, holder } booleans. */
export function drawFrame(ctx, index, frame, on) {
  const { width, height } = ctx.canvas;
  ctx.clearRect(0, 0, width, height);
  const lw = Math.max(2, width / 640);
  const people = playersAt(index, frame);
  const byId = new Map(people.map((p) => [p.id, p]));

  if (on.holder) {
    const ids = contestAt(index, frame);
    if (ids && ids.length > 1) {
      const pts = ids.map((i) => byId.get(i)).filter(Boolean);
      if (pts.length > 1) {
        const xs = pts.flatMap((p) => [p.box[0], p.box[2]]);
        const ys = pts.map((p) => p.box[3]);
        const cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = ys.reduce((a, b) => a + b) / ys.length;
        const rx = (Math.max(...xs) - Math.min(...xs)) / 2 + 40 * lw;
        ring(ctx, cx, cy, rx, rx * 0.32, "rgba(255,255,255,0.9)", lw * 1.5, "rgba(255,255,255,0.12)");
      }
    }
    const h = holderAt(index, frame);
    const p = h && byId.get(h.id);
    if (p) {
      const [x1, , x2, y2] = p.box;
      const rx = Math.max((x2 - x1) * 0.9, 18);
      ring(ctx, (x1 + x2) / 2, y2, rx, rx * 0.35, HOLDER, lw * 2.5, "rgba(37,99,235,0.3)");
    }
  }

  if (on.players) {
    ctx.font = `${Math.max(12, width / 80)}px sans-serif`;
    for (const p of people) {
      const [x1, y1, x2, y2] = p.box;
      const color = p.cls === "referee" ? TEAM.ref : TEAM[p.team] || TEAM["?"];
      ctx.lineWidth = lw;
      ctx.strokeStyle = color;
      ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
      const tag = p.cls === "goaltender" ? `G ${p.id}` : p.cls === "referee" ? `R ${p.id}` : `${p.id}`;
      ctx.fillStyle = color;
      ctx.fillText(tag, x1, Math.max(12, y1 - 4));
    }
  }

  if (on.puck) {
    const pk = puckAt(index, frame);
    if (pk) {
      ctx.setLineDash(pk.seen ? [] : [4 * lw, 3 * lw]);
      ring(ctx, pk.x, pk.y, 10 * lw, 10 * lw, "#facc15", lw * 1.5);
      ctx.setLineDash([]);
    }
  }
}
