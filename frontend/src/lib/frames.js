// Fast per-frame lookups over the result JSON.

function lowerBound(arr, v) {
  let lo = 0, hi = arr.length;
  while (lo < hi) {
    const mid = (lo + hi) >> 1;
    if (arr[mid] < v) lo = mid + 1; else hi = mid;
  }
  return lo;
}

export function buildIndex(data) {
  const contest = new Map();
  data.contest.f.forEach((f, i) => contest.set(f, data.contest.ids[i]));
  return { data, contest };
}

export function playersAt(index, frame) {
  const out = [];
  for (const p of index.data.players) {
    const i = lowerBound(p.f, frame);
    if (i < p.f.length && p.f[i] === frame) out.push({ id: p.id, cls: p.cls, team: p.team, box: p.b[i] });
  }
  return out;
}

export function puckAt(index, frame) {
  const pk = index.data.puck;
  const i = lowerBound(pk.f, frame);
  if (i < pk.f.length && pk.f[i] === frame) return { x: pk.x[i], y: pk.y[i], seen: pk.s[i] === 1 };
  return null;
}

export function holderAt(index, frame) {
  for (const h of index.data.holders) if (frame >= h.f0 && frame <= h.f1) return h;
  return null;
}

export const contestAt = (index, frame) => index.contest.get(frame) || null;
