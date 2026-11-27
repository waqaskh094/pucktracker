"""Puck tracker: Kalman filter + gating + coasting + RTS smoothing (ported from the puck notebook)."""
import numpy as np
import pandas as pd

EMPTY = np.zeros((0, 3))


def track_puck(det: pd.DataFrame, start: int, end: int, fps: float, cfg) -> pd.DataFrame:
    """det: columns frame,x,y,w,h,conf (all puck candidates). Returns one row per frame start..end-1."""
    F = np.array([[1, 0, 1, 0], [0, 1, 0, 1], [0, 0, 1, 0], [0, 0, 0, 1]], float)
    Fd = F.copy(); Fd[2, 2] = Fd[3, 3] = cfg.coast_damp
    H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], float)
    Q = np.diag([cfg.q_pos ** 2, cfg.q_pos ** 2, cfg.q_vel ** 2, cfg.q_vel ** 2])
    R = np.eye(2) * cfg.r_pos ** 2
    P0 = np.diag([cfg.r_pos ** 2, cfg.r_pos ** 2, cfg.v0_std ** 2, cfg.v0_std ** 2])

    def kf_predict(x, P, Fm):
        return Fm @ x, Fm @ P @ Fm.T + Q

    def kf_update(x, P, z):
        S = H @ P @ H.T + R
        K = P @ H.T @ np.linalg.inv(S)
        return x + K @ (z - H @ x), (np.eye(4) - K @ H) @ P

    by_frame = {int(f): g[["x", "y", "conf"]].to_numpy() for f, g in det.groupby("frame")} if len(det) else {}

    def run_tracker():
        segs, entries = [], []
        x = P = None
        misses = 0
        pend = None

        def close():
            nonlocal entries
            while entries and not entries[-1]["det"]:
                entries.pop()
            if sum(e["det"] for e in entries) >= cfg.min_seg_dets:
                segs.append(entries)
            entries = []

        def start_at(f, c):
            xs = np.array([c[0], c[1], 0.0, 0.0])
            entries.append(dict(f=f, xp=xs.copy(), Pp=P0.copy(), xf=xs.copy(), Pf=P0.copy(),
                                F=F, det=True, conf=float(c[2])))
            return xs, P0.copy()

        for f in range(start, end):
            cands = by_frame.get(f, EMPTY)
            if x is None:
                good = cands[cands[:, 2] >= cfg.init_conf]
                if len(good):
                    x, P = start_at(f, good[np.argmax(good[:, 2])]); misses = 0
                continue

            Fm = F if misses == 0 else Fd
            xp, Pp = kf_predict(x, P, Fm)
            gate = cfg.gate_px + cfg.gate_speed * np.hypot(xp[2], xp[3]) + cfg.gate_grow * misses

            match, override = None, None
            if len(cands):
                d = np.hypot(cands[:, 0] - xp[0], cands[:, 1] - xp[1])
                inside = d <= gate
                if inside.any():
                    score = cands[:, 2] * np.exp(-d / cfg.dist_scale)
                    score[~inside] = -1.0
                    match = int(np.argmax(score))
                outside = np.where(~inside)[0]
                if len(outside):
                    j = outside[np.argmax(cands[outside, 2])]
                    if cands[j, 2] >= cfg.override_conf and (match is None or cands[match, 2] < cfg.weak_conf):
                        override = j

            confirmed = False
            if override is not None:
                c = cands[override]
                if pend is not None and pend[0] == f - 1 and np.hypot(c[0] - pend[1], c[1] - pend[2]) <= cfg.gate_px + 40:
                    confirmed = True
                else:
                    pend = (f, c[0], c[1])

            if confirmed:
                close()
                x, P = start_at(f, cands[override]); misses = 0; pend = None
            elif match is not None:
                c = cands[match]
                x, P = kf_update(xp, Pp, c[:2]); misses = 0
                entries.append(dict(f=f, xp=xp, Pp=Pp, xf=x.copy(), Pf=P.copy(), F=Fm, det=True, conf=float(c[2])))
            else:
                x, P = xp, Pp; misses += 1
                entries.append(dict(f=f, xp=xp.copy(), Pp=Pp.copy(), xf=x.copy(), Pf=P.copy(), F=Fm, det=False, conf=0.0))
                if misses > cfg.max_coast:
                    close(); x = None
        close()
        return segs

    def rts_smooth(entries):
        n = len(entries)
        xs = [None] * n
        xs[-1] = entries[-1]["xf"]
        for t in range(n - 2, -1, -1):
            C = entries[t]["Pf"] @ entries[t + 1]["F"].T @ np.linalg.inv(entries[t + 1]["Pp"])
            xs[t] = entries[t]["xf"] + C @ (xs[t + 1] - entries[t + 1]["xp"])
        return np.array(xs)

    segs = run_tracker()
    n = end - start
    tx, ty = np.full(n, np.nan), np.full(n, np.nan)
    status = np.array(["lost"] * n, dtype=object)
    tconf = np.full(n, np.nan)
    for entries in segs:
        pos = rts_smooth(entries) if cfg.smooth else np.array([e["xf"] for e in entries])
        for e, p in zip(entries, pos):
            i = e["f"] - start
            tx[i], ty[i] = p[0], p[1]
            status[i] = "detected" if e["det"] else "interpolated"
            tconf[i] = e["conf"] if e["det"] else np.nan
    res = pd.DataFrame({"frame": np.arange(start, end)})
    res["time_s"] = res.frame / fps
    res["trk_x"], res["trk_y"], res["status"], res["trk_conf"] = tx, ty, status, tconf
    raw = np.full((n, 3), np.nan)
    for f, c in by_frame.items():
        if start <= f < end:
            k = np.argmax(c[:, 2])
            if c[k, 2] >= cfg.raw_conf:
                raw[f - start] = c[k]
    res["raw_x"], res["raw_y"], res["raw_conf"] = raw[:, 0], raw[:, 1], raw[:, 2]
    return res
