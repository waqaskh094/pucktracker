"""Build the JSON the frontend draws from. Coordinates are in video pixels; frames are 0-based."""
import numpy as np
import pandas as pd


def _runs(frames, keys):
    """Group consecutive frames with equal keys into [f0, f1, key] runs."""
    out, start, prev = [], None, None
    last_f = None
    for f, k in zip(frames, keys):
        if start is None:
            start, prev, last_f = f, k, f
        elif k == prev and f == last_f + 1:
            last_f = f
        else:
            out.append((start, last_f, prev)); start, prev, last_f = f, k, f
    if start is not None:
        out.append((start, last_f, prev))
    return out


def build_result(info, n_frames, players: pd.DataFrame, res: pd.DataFrame, poss: pd.DataFrame, stats: dict):
    tracks = []
    for tid, g in players.groupby("id"):
        g = g.sort_values("frame")
        tracks.append({
            "id": int(tid), "cls": g.cls.iat[0], "team": g.team.iat[0],
            "f": [int(v) for v in g.frame.values],
            "b": [[int(round(a)), int(round(b)), int(round(c)), int(round(d))]
                  for a, b, c, d in zip(g.x1, g.y1, g.x2, g.y2)],
        })
    r = res[res.status != "lost"]
    puck = {
        "f": [int(v) for v in r.frame.values],
        "x": [round(float(v), 1) for v in r.trk_x.values],
        "y": [round(float(v), 1) for v in r.trk_y.values],
        "s": [1 if s == "detected" else 0 for s in r.status.values],
    }
    h = poss[poss.holder_id >= 0]
    holders = [{"f0": int(a), "f1": int(b), "id": int(k[0]), "state": k[1]}
               for a, b, k in _runs(h.frame.values, list(zip(h.holder_id.values, h.state.values)))]
    c = poss[poss.contested]
    contest = {"f": [int(v) for v in c.frame.values],
               "ids": [[int(i) for i in s.split(";") if i] for s in c.contest_ids.values]}
    return {
        "version": 1,
        "video": {"fps": info["fps"], "width": info["width"], "height": info["height"], "frames": int(n_frames), "start": float(info.get("start_s", 0.0))},
        "players": tracks, "puck": puck, "holders": holders, "contest": contest, "stats": stats,
    }
