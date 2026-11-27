"""Local server for testing without a GPU or Modal. `python dev_server.py [--fake]`"""
import json, os, sys, threading, time, traceback

import uvicorn

from api import Runner, build_app
from hockey_core import Config, process_video


class LocalRunner(Runner):
    def __init__(self, model, cfg):
        self.model, self.cfg, self.jobs = model, cfg, {}

    def submit(self, job_id, path, start=0.0, end=None):
        self.jobs[job_id] = dict(state="queued", stage="Queued", progress=0.0)
        threading.Thread(target=self._run, args=(job_id, path, start, end), daemon=True).start()

    def _run(self, jid, path, start, end):
        j = self.jobs[jid]
        j.update(state="running")
        try:
            def prog(stage, frac): j.update(stage=stage, progress=round(frac, 3))
            j["result"] = process_video(path, self.model, self.cfg, prog, start, end)
            j.update(state="done", stage="Done", progress=1.0)
        except Exception as e:
            traceback.print_exc()
            j.update(state="error", error=str(e))
        finally:
            try: os.remove(path)
            except OSError: pass

    def status(self, jid):
        j = self.jobs.get(jid)
        if not j: return dict(state="error", error="Unknown job")
        return {k: v for k, v in j.items() if k != "result"}

    def result(self, jid):
        return self.jobs.get(jid, {}).get("result")


if __name__ == "__main__":
    cfg = Config()
    if "--fake" in sys.argv:
        sys.path.insert(0, "tests"); import fake; model = fake.FakeYOLO("x"); cfg = Config(imgsz=640)
    else:
        from ultralytics import YOLO
        model = YOLO(os.environ.get("WEIGHTS", "weights/best.pt"))
    uvicorn.run(build_app(LocalRunner(model, cfg), "/tmp/uploads", cfg=cfg), host="127.0.0.1", port=8000)
