"""Player clean-up, track joining and team assignment (ported from the player notebook)."""
import cv2
import numpy as np
import pandas as pd

RAW_COLS = ["frame", "raw_id", "cls", "conf", "x1", "y1", "x2", "y2", "cL", "cA", "cB"]


def torso_lab(fr, x1, y1, x2, y2):
    """Median Lab colour of the upper-body area of a box (OpenCV 8-bit Lab). NaN if the box is too small."""
    H_, W_ = fr.shape[:2]
    bw, bh = x2 - x1, y2 - y1
    xa, xb = int(max(0, x1 + 0.30 * bw)), int(min(W_, x2 - 0.30 * bw))
    ya, yb = int(max(0, y1 + 0.20 * bh)), int(min(H_, y1 + 0.55 * bh))
    if xb - xa < 3 or yb - ya < 3:
        return (np.nan, np.nan, np.nan)
    lab = cv2.cvtColor(fr[ya:yb, xa:xb], cv2.COLOR_BGR2LAB).reshape(-1, 3)
    m = np.median(lab, axis=0)
    return (float(m[0]), float(m[1]), float(m[2]))


def _crowded(df, occ_frac):
    out = pd.Series(False, index=df.index)
    for f, g in df.groupby("frame"):
        if len(g) < 2:
            continue
        b = g[["x1", "y1", "x2", "y2"]].values
        iw = np.clip(np.minimum(b[:, None, 2], b[None, :, 2]) - np.maximum(b[:, None, 0], b[None, :, 0]), 0, None)
        ih = np.clip(np.minimum(b[:, None, 3], b[None, :, 3]) - np.maximum(b[:, None, 1], b[None, :, 1]), 0, None)
        area = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
        frac = iw * ih / np.maximum(area[:, None], 1)
        np.fill_diagonal(frac, 0)
        out.loc[g.index] = frac.max(axis=1) > occ_frac
    return out


def clean_players(raw: pd.DataFrame, vw: int, cfg):
    """raw: columns RAW_COLS. Returns (players DataFrame, info dict)."""
    sc = vw / 1920.0
    w3 = np.array([cfg.lab_l_weight, 1.0, 1.0])
    d = raw.copy()
    d["fx"] = (d.x1 + d.x2) / 2
    d["fy"] = d.y2
    n_raw = d.raw_id.nunique()

    d["usable"] = ((d.cls != "referee") & (d.conf >= cfg.team_min_conf) & ((d.y2 - d.y1) >= cfg.min_box_h * sc)
                   & d.cL.notna() & ~_crowded(d, cfg.occ_frac))

    def auto_refs(df):
        u = df[df.usable & (df.cls == "player")]
        if len(u) < 40:
            return None
        from sklearn.cluster import KMeans
        u = u.sample(min(len(u), 6000), random_state=0)
        km = KMeans(n_clusters=2, n_init=10, random_state=0).fit(u[["cL", "cA", "cB"]].values * w3)
        c = km.cluster_centers_ / w3
        c = c[np.argsort(-c[:, 0])]
        return c[0], c[1]

    def votes(df, ref_a, ref_b):
        f = df[["cL", "cA", "cB"]].values * w3
        da = np.linalg.norm(f - ref_a * w3, axis=1)
        db = np.linalg.norm(f - ref_b * w3, axis=1)
        m = (db - da) / (da + db + 1e-6)
        v = np.where(m >= cfg.margin_min, "A", np.where(m <= -cfg.margin_min, "B", ""))
        v = np.where(df.usable.values & ~np.isnan(m), v, "")
        return pd.Series(v, index=df.index)

    def track_team(df, vote, key="id"):
        t = pd.DataFrame({"k": df[key].values, "v": vote.values})
        c = t.groupby("k").v.value_counts().unstack(fill_value=0)
        for col in ("A", "B"):
            if col not in c:
                c[col] = 0
        n_ = c["A"] + c["B"]
        share = np.where(n_ > 0, np.maximum(c["A"], c["B"]) / np.maximum(n_, 1), 0.0)
        team = np.where((n_ >= cfg.min_votes) & (share >= cfg.vote_share), np.where(c["A"] >= c["B"], "A", "B"), "?")
        return pd.DataFrame({"team": team, "nA": c["A"], "nB": c["B"], "share": share.round(2)}, index=c.index.rename(key))

    def split_flips(df, vote):
        df = df.sort_values(["id", "frame"]).copy()
        new_id = df.id.copy(); nxt = int(df.id.max()) + 1; n_split = 0
        for i, g in df.groupby("id"):
            if g.cls.iat[0] == "referee":
                continue
            num = vote.loc[g.index].map({"A": 1, "B": -1}).fillna(0).values
            if (num != 0).sum() < cfg.min_votes:
                continue
            sg = np.sign(pd.Series(num).rolling(cfg.team_win, center=True, min_periods=1).sum().values)
            s_ = pd.Series(np.where(sg == 0, np.nan, sg)).ffill().bfill().values
            runs, st = [], 0
            for k in range(1, len(s_) + 1):
                if k == len(s_) or s_[k] != s_[st]:
                    runs.append([s_[st], st, k]); st = k
            while len(runs) > 1:
                lens = [r[2] - r[1] for r in runs]; j = int(np.argmin(lens))
                if lens[j] >= cfg.split_min:
                    break
                nb = 1 if j == 0 else (j - 1 if j == len(runs) - 1 or lens[j - 1] >= lens[j + 1] else j + 1)
                runs[nb][1] = min(runs[nb][1], runs[j][1]); runs[nb][2] = max(runs[nb][2], runs[j][2])
                del runs[j]
                m = [runs[0]]
                for r in runs[1:]:
                    if r[0] == m[-1][0]:
                        m[-1][2] = r[2]
                    else:
                        m.append(r)
                runs = m
            for r in runs[1:]:
                new_id.loc[g.index[r[1]:r[2]]] = nxt; nxt += 1; n_split += 1
        df["id"] = new_id
        return df, n_split

    refs = auto_refs(d)
    d["vote"] = votes(d, *refs) if refs else ""
    raw_team = track_team(d, d.vote, "raw_id")["team"] if refs else pd.Series("?", index=d.raw_id.unique())

    id_map = {i: i for i in d.raw_id.unique()}
    n_joined = n_blocked = 0
    if cfg.relink:
        tr = d.sort_values("frame").groupby("raw_id").agg(
            cls=("cls", lambda s: s.mode().iat[0]), f0=("frame", "min"), f1=("frame", "max"),
            fx0=("fx", "first"), fy0=("fy", "first"), fx1=("fx", "last"), fy1=("fy", "last")).sort_values("f0")
        tr["team"] = raw_team.reindex(tr.index).fillna("?")
        taken = set()
        for t, row in tr.iterrows():
            cand = tr[(tr.f1 < row.f0) & (row.f0 - tr.f1 <= cfg.relink_gap) & (tr.cls == row.cls)
                      & (~tr.index.isin(taken)) & (tr.index != t)]
            if cand.empty:
                continue
            dist = np.hypot(cand.fx1 - row.fx0, cand.fy1 - row.fy0)
            dist = dist[dist <= cfg.relink_px * sc]
            for best in dist.sort_values().index:
                if row.team in ("A", "B") and cand.loc[best, "team"] in ("A", "B") and row.team != cand.loc[best, "team"]:
                    n_blocked += 1
                    continue
                id_map[t] = id_map[best]; taken.add(best); n_joined += 1
                break
    d["id"] = d.raw_id.map(id_map)
    d["cls"] = d.groupby("id").cls.transform(lambda s: s.mode().iat[0])

    n_split = 0
    if cfg.split_flips and refs:
        d, n_split = split_flips(d, d.vote)

    length = d.groupby("id").frame.transform("size")
    d = d[length >= cfg.min_track_len].copy()
    tt = track_team(d, d.vote, "id") if refs else None
    d["team"] = d.id.map(tt["team"]).fillna("?") if refs else "?"
    d.loc[d.cls == "referee", "team"] = "ref"

    players = d[["frame", "id", "raw_id", "cls", "team", "vote", "conf", "x1", "y1", "x2", "y2", "fx", "fy"]] \
        .sort_values(["frame", "id"]).reset_index(drop=True)
    info = dict(raw_ids=int(n_raw), joined=int(n_joined), blocked=int(n_blocked), split=int(n_split),
                final_tracks=int(d.id.nunique()), teams_found=bool(refs))
    return players, info
