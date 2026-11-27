import sys, json, time
sys.path.insert(0, "/home/claude/app/backend"); sys.path.insert(0, "/home/claude/app/backend/tests")
import fake
from hockey_core import Config, process_video
cfg = Config(imgsz=640, min_track_len=15)
model = fake.FakeYOLO("x")
log = []
t = time.time()
out = process_video("/tmp/hc/clip1.mp4", model, cfg, lambda s, f: log.append((s, round(f, 2))))
print("secs", round(time.time() - t, 1), "stages", sorted({s for s, _ in log}))
print("stats", out["stats"])
print("players", len(out["players"]), [(p["id"], p["cls"], p["team"], len(p["f"])) for p in out["players"]])
print("puck pts", len(out["puck"]["f"]), "holders", out["holders"][:4], "contest", len(out["contest"]["f"]))
json.dumps(out)  # must be serialisable
assert out["video"]["frames"] == 120 and out["puck"]["f"] and out["players"]
assert all(len(p["f"]) == len(p["b"]) for p in out["players"])
print("OK")

# section selection: frames 30..90 of the 120-frame clip
out2 = process_video("/tmp/hc/clip1.mp4", fake.FakeYOLO("x"), cfg, None, 1.0, 3.0)
print("section frames", out2["video"]["frames"], "start", out2["video"]["start"], "puck pts", len(out2["puck"]["f"]))
assert out2["video"]["frames"] == 60 and out2["video"]["start"] == 1.0 and max(out2["puck"]["f"]) < 60
try:
    process_video("/tmp/hc/clip1.mp4", fake.FakeYOLO("x"), Config(imgsz=640, max_seconds=2), None, 0, 3.5)
except ValueError as e: print("too long ->", e)
print("OK2")
