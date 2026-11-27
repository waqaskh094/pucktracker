"""Modal deployment. Deploy with: modal deploy modal_app.py   (weights at backend/weights/best.pt)"""
import os

import modal

APP_NAME = "hockey-tracker"
app = modal.App(APP_NAME)

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("ffmpeg", "libgl1", "libglib2.0-0")
    .pip_install("ultralytics==8.3.*", "opencv-python-headless", "scikit-learn", "pandas", "numpy",
                 "scipy", "lap", "starlette", "python-multipart", "uvicorn")
    .add_local_python_source("hockey_core", "api")
    .add_local_file(os.path.join(os.path.dirname(__file__), "weights", "best.pt"), "/weights/best.pt")
)

uploads = modal.Volume.from_name("hockey-uploads", create_if_missing=True)
progress = modal.Dict.from_name("hockey-progress", create_if_missing=True)
results = modal.Volume.from_name("hockey-results", create_if_missing=True)
UP, RES = "/uploads", "/results"


@app.cls(image=image, gpu="T4", timeout=1200, volumes={UP: uploads, RES: results},
         scaledown_window=120, max_containers=3)
class Worker:
    @modal.enter()
    def load(self):
        from ultralytics import YOLO
        self.model = YOLO("/weights/best.pt")
        self.model.to("cuda")

    @modal.method()
    def run(self, job_id: str, filename: str, start: float = 0.0, end: float = None):
        import json
        from hockey_core import Config, process_video
        uploads.reload()
        path = f"{UP}/{filename}"

        def prog(stage, frac):
            progress[job_id] = dict(state="running", stage=stage, progress=round(frac, 3))

        try:
            out = process_video(path, self.model, Config(), prog, start, end)
            with open(f"{RES}/{job_id}.json", "w") as fh:
                json.dump(out, fh)
            results.commit()
            progress[job_id] = dict(state="done", stage="Done", progress=1.0)
        except Exception as e:  # shown to the user
            progress[job_id] = dict(state="error", error=str(e))
        finally:
            try: os.remove(path); uploads.commit()
            except OSError: pass


class ModalRunner:
    def submit(self, job_id, path, start=0.0, end=None):
        uploads.commit()
        progress[job_id] = dict(state="queued", stage="Queued", progress=0.0)
        Worker().run.spawn(job_id, os.path.basename(path), start, end)

    def status(self, job_id):
        try:
            return progress[job_id]
        except KeyError:
            return dict(state="error", error="Unknown job")

    def result(self, job_id):
        import json
        results.reload()
        try:
            with open(f"{RES}/{job_id}.json") as fh:
                return json.load(fh)
        except FileNotFoundError:
            return None


@app.function(image=image, volumes={UP: uploads, RES: results}, timeout=600)
@modal.asgi_app()
def web():
    from api import build_app
    origins = os.environ.get("ALLOWED_ORIGINS", "*").split(",")
    return build_app(ModalRunner(), UP, cors_origins=origins)
