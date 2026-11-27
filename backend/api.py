"""HTTP API (Starlette). Backend-agnostic: pass a Runner with submit/status/result."""
import os
import uuid

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse
from starlette.routing import Route

from hockey_core.config import Config

ALLOWED_EXT = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}


class Runner:
    """Interface. status() -> dict(state: queued|running|done|error, stage, progress, error)."""
    def submit(self, job_id: str, path: str, start: float = 0.0, end=None) -> None: ...
    def status(self, job_id: str) -> dict: ...
    def result(self, job_id: str): ...


def build_app(runner, upload_dir, cors_origins=("*",), cfg=None):
    cfg = cfg or Config()
    os.makedirs(upload_dir, exist_ok=True)

    async def health(request):
        return JSONResponse({"ok": True, "max_seconds": cfg.max_seconds, "max_mb": cfg.max_bytes // (1024 * 1024)})

    async def create(request):
        form = await request.form()
        up = form.get("video")
        if up is None or not hasattr(up, "read"):
            return JSONResponse({"error": "Send the clip in a form field named 'video'"}, status_code=400)
        ext = os.path.splitext(up.filename or "")[1].lower()
        if ext not in ALLOWED_EXT:
            return JSONResponse({"error": f"Unsupported file type {ext or '(none)'}"}, status_code=415)
        try:
            start = float(form.get("start") or 0)
            end = float(form.get("end")) if form.get("end") else None
        except ValueError:
            return JSONResponse({"error": "start and end must be numbers"}, status_code=400)
        if start < 0 or (end is not None and end - start > cfg.max_seconds + 0.5):
            return JSONResponse({"error": f"Pick a section of at most {cfg.max_seconds:.0f} s"}, status_code=400)
        job_id = uuid.uuid4().hex[:12]
        path = os.path.join(upload_dir, job_id + ext)
        size = 0
        with open(path, "wb") as fh:
            while chunk := await up.read(1024 * 1024):
                size += len(chunk)
                if size > cfg.max_bytes:
                    fh.close(); os.remove(path)
                    return JSONResponse({"error": f"File is over {cfg.max_bytes // (1024 * 1024)} MB"}, status_code=413)
                fh.write(chunk)
        runner.submit(job_id, path, start, end)
        return JSONResponse({"job_id": job_id}, status_code=202)

    async def status(request):
        return JSONResponse(runner.status(request.path_params["job_id"]))

    async def result(request):
        jid = request.path_params["job_id"]
        st = runner.status(jid)
        if st["state"] == "error":
            return JSONResponse(st, status_code=422)
        if st["state"] != "done":
            return JSONResponse(st, status_code=202)
        data = runner.result(jid)
        if data is None:
            return JSONResponse({"error": "Result expired"}, status_code=410)
        return JSONResponse(data)

    return Starlette(
        routes=[Route("/api/health", health), Route("/api/jobs", create, methods=["POST"]),
                Route("/api/jobs/{job_id}", status), Route("/api/jobs/{job_id}/result", result)],
        middleware=[Middleware(CORSMiddleware, allow_origins=list(cors_origins), allow_methods=["*"], allow_headers=["*"])],
    )
