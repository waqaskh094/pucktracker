import json, os, sys, types, shutil
import numpy as np, cv2; np.random.seed(1)


W, H, N, FPSV = 640, 360, 120, 30
os.makedirs("/tmp/hc", exist_ok=True)

# truth: id -> (cls, colour BGR, start xy, velocity)
people = {
  1: ("player", (240, 240, 240), (80, 200), (4, 0)), 2: ("player", (235, 235, 235), (150, 260), (3, -1)),
  3: ("player", (245, 245, 245), (300, 150), (-2, 1)), 4: ("player", (40, 40, 60), (400, 220), (-3, 0)),
  5: ("player", (30, 30, 50), (500, 120), (-2, 1)), 6: ("player", (45, 35, 55), (250, 300), (2, -2)),
  7: ("goaltender", (40, 40, 60), (580, 200), (0, 0)), 8: ("referee", (0, 0, 0), (320, 100), (1, 1)),
}
def box(i, f):
    c, col, (x, y), (vx, vy) = people[i]
    cx, cy = x + vx * f, y + vy * f
    return cx - 12, cy - 40, cx + 12, cy
vw = cv2.VideoWriter("/tmp/hc/clip1.mp4", cv2.VideoWriter_fourcc(*"mp4v"), FPSV, (W, H))
frames = []
for f in range(N):
    img = np.full((H, W, 3), 210, np.uint8)
    for i in people:
        x1, y1, x2, y2 = [int(v) for v in box(i, f)]
        cv2.rectangle(img, (x1, y1), (x2, y2), tuple(int(np.clip(v + np.random.randint(-12, 13), 0, 255)) for v in people[i][1]), -1)
    cv2.circle(img, (int(60 + 4.5 * f), int(150 + 30 * np.sin(f / 10))), 4, (0, 0, 0), -1)
    vw.write(img)
vw.release()

class Arr:
    def __init__(s, a): s.a = np.asarray(a)
    def cpu(s): return s
    def numpy(s): return s.a
    def __len__(s): return len(s.a)
class Boxes:
    def __init__(s, xyxy, conf, cls, ids):
        s.xyxy, s.conf, s.cls, s.id = Arr(xyxy), Arr(conf), Arr(cls), (Arr(ids) if ids is not None else None)
    def __len__(s): return len(s.xyxy)
class Res: 
    def __init__(s, b): s.boxes = b
class FakeYOLO:
    names = {0: "centerIce", 1: "faceoff", 2: "goal", 3: "goaltender", 4: "player", 5: "puck", 6: "referee"}
    def __init__(s, w): s.predictor = "old"; s.f = -1
    def predict(s, batch, **kw):
        out = []
        for fr in batch:
            s.pf = getattr(s, "pf", -1) + 1; f = s.pf
            if f % 4 == 3: out.append(Res(Boxes(np.zeros((0, 4)), [], [], None))); continue
            b = Boxes([[60 + 4.5 * f, 150 + 30 * np.sin(f / 10), 8, 8]], [0.7], [5], None)
            b.xywh = b.xyxy
            out.append(Res(b))
        return out
    def track(s, fr, **kw):
        assert s.predictor is None or s.predictor == "set"
        s.f += 1; f = s.f
        xyxy, conf, cls, ids = [], [], [], []
        cid = {"player": 4, "goaltender": 3, "referee": 6}
        for i, (c, *_r) in people.items():
            if i == 3 and 40 <= f < 44: continue
            if i == 3 and f < 0: continue            # missed for a few frames
            tid = i if not (i == 2 and f >= 45) else 20      # ID break for person 2 at frame 45
            if f >= 60 and i in (3, 5): tid = 8 - i          # ID swap: tracks 3 and 5 swap people at frame 60
            if i == 6 and f < 50: continue
            xyxy.append(box(i, f)); conf.append(0.8); cls.append(cid[c]); ids.append(tid)
        if 10 <= f < 15:                                      # short noise track
            xyxy.append((5, 5, 20, 40)); conf.append(0.3); cls.append(4); ids.append(99)
        if not xyxy: return [Res(Boxes(np.zeros((0, 4)), [], [], None))]
        s.predictor = "set"
        return [Res(Boxes(xyxy, conf, cls, ids))]
