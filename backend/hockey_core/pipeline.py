"""End-to-end: video file -> result dict (see schema.py)."""
import numpy as np

from .config import Config
from .detect import detect_puck, track_players, video_info
from .players import clean_players
from .possession import compute_possession
from .puck import track_puck
from .schema import build_result


def process_video(path, model, cfg=None, progress=None, start_s=0.0, end_s=None):
    """Process the section [start_s, end_s] of the clip (whole clip if end_s is None).
    Output frame numbers count from the start of the section. progress(stage, fraction 0..1) is optional."""
    cfg = cfg or Config()
    report = progress or (lambda stage, frac: None)
    info = video_info(path)
    if info["frames"] <= 0:
        raise ValueError("The video has no frames")
    total_s = info["frames"] / info["fps"]
    start_s = max(0.0, float(start_s or 0.0))
    end_s = total_s if end_s is None else min(float(end_s), total_s)
    if end_s - start_s < 0.5:
        raise ValueError("The selected section is too short")
    if end_s - start_s > cfg.max_seconds + 0.5:
        raise ValueError(f"Selected section is too long (limit {cfg.max_seconds:.0f} s)")
    first = int(round(start_s * info["fps"]))
    n = min(int(round(end_s * info["fps"])), info["frames"]) - first
    info["start_s"] = start_s

    report("Finding the puck", 0.0)
    det, n1 = detect_puck(model, path, n, cfg, lambda p: report("Finding the puck", 0.35 * p), first)
    report("Tracking players", 0.35)
    raw, n2 = track_players(model, path, n, cfg, lambda p: report("Tracking players", 0.35 + 0.55 * p), first)
    n = min(n, n1, n2)

    report("Linking tracks", 0.92)
    res = track_puck(det, 0, n, info["fps"], cfg)
    if len(raw):
        players, pinfo = clean_players(raw, info["width"], cfg)
    else:
        import pandas as pd
        players = pd.DataFrame(columns=["frame", "id", "raw_id", "cls", "team", "vote", "conf", "x1", "y1", "x2", "y2", "fx", "fy"])
        pinfo = dict(raw_ids=0, joined=0, blocked=0, split=0, final_tracks=0, teams_found=False)

    report("Working out who has the puck", 0.96)
    poss = compute_possession(players, res, 0, n, cfg)

    lost = float((res.status == "lost").mean())
    stats = dict(frames=int(n), puck_frames_pct=round(100 * (1 - lost), 1), **pinfo,
                 contested_pct=round(100 * float(poss.contested.mean()), 1))
    out = build_result(info, n, players, res, poss, stats)
    report("Done", 1.0)
    return out
