"""Detector passes: puck candidates (batched predict) and player tracking (BoT-SORT, per frame)."""
import os
import tempfile

import cv2
import numpy as np
import pandas as pd

from .players import RAW_COLS, torso_lab


def video_info(path):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise ValueError("Cannot open the video file")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    return dict(fps=float(fps), frames=n, width=w, height=h)


def detect_puck(model, path, n_frames, cfg, progress=None, start=0):
    puck = [k for k, v in model.names.items() if v == "puck"][0]
    rows, f = [], 0
    cap = cv2.VideoCapture(path)
    if start:
        cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    end = n_frames
    while f < end:
        batch, idxs = [], []
        while len(batch) < cfg.batch and f < end:
            ok, fr = cap.read()
            if not ok:
                end = f
                break
            batch.append(fr); idxs.append(f); f += 1
        if not batch:
            break
        results = model.predict(batch, imgsz=cfg.imgsz, conf=cfg.puck_conf_low, classes=[puck], half=True, verbose=False)
        for fi, r in zip(idxs, results):
            if len(r.boxes):
                xywh = r.boxes.xywh.cpu().numpy(); cf = r.boxes.conf.cpu().numpy()
                for (x, y, w, h), c in zip(xywh, cf):
                    rows.append((fi, float(x), float(y), float(w), float(h), float(c)))
        if progress:
            progress(f / max(n_frames, 1))
    cap.release()
    return pd.DataFrame(rows, columns=["frame", "x", "y", "w", "h", "conf"]), end


def _tracker_yaml(cfg):
    path = os.path.join(tempfile.gettempdir(), "botsort_players.yaml")
    with open(path, "w") as fh:
        fh.write(f"""tracker_type: botsort
track_high_thresh: {cfg.track_high}
track_low_thresh: {cfg.track_low}
new_track_thresh: {cfg.new_track}
track_buffer: {cfg.track_buffer}
match_thresh: {cfg.match_thresh}
fuse_score: True
gmc_method: {cfg.gmc_method}
proximity_thresh: 0.5
appearance_thresh: 0.8
with_reid: False
""")
    return path


def track_players(model, path, n_frames, cfg, progress=None, start=0):
    name2id = {v: k for k, v in model.names.items()}
    class_ids = [name2id[c] for c in cfg.classes]
    yaml_path = _tracker_yaml(cfg)
    rows = []
    cap = cv2.VideoCapture(path)
    if start:
        cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    model.predictor = None
    end = n_frames
    for f in range(n_frames):
        ok, fr = cap.read()
        if not ok:
            end = f
            break
        r = model.track(fr, persist=True, tracker=yaml_path, imgsz=cfg.imgsz, conf=cfg.player_conf_low,
                        classes=class_ids, half=True, verbose=False)[0]
        b = r.boxes
        if b is not None and b.id is not None and len(b):
            xyxy = b.xyxy.cpu().numpy(); cf = b.conf.cpu().numpy()
            cl = b.cls.cpu().numpy().astype(int); ids = b.id.cpu().numpy().astype(int)
            for (x1, y1, x2, y2), c, k, i in zip(xyxy, cf, cl, ids):
                rows.append((f, int(i), model.names[int(k)], float(c), float(x1), float(y1), float(x2), float(y2),
                             *torso_lab(fr, x1, y1, x2, y2)))
        if progress and f % 10 == 0:
            progress(f / max(n_frames, 1))
    cap.release()
    return pd.DataFrame(rows, columns=RAW_COLS), end
