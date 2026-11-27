# Hockey Tracker – deploy guide

Browser → **Modal** (GPU, YOLOv8s + BoT-SORT + puck tracker) → JSON → browser draws the overlays.
The toggles only change what is drawn, so they respond instantly.

```
backend/   hockey_core/ (tracking code)  api.py  modal_app.py  dev_server.py  precompute_samples.py
frontend/  React + Tailwind v4 (Vite)
```

## 1. Backend on Modal (once)
```bash
pip install modal && modal setup          # free account, add a card for GPU use
cp <your>/runs/exp1_s_1280/weights/best.pt backend/weights/best.pt
cd backend
modal deploy modal_app.py                 # prints a URL ending in .modal.run
```
Check it: open `<that URL>/api/health` → `{"ok": true, ...}`.
First request after idle takes ~30–60 s (GPU cold start). T4 ≈ 30 ms/frame, so a 30 s clip ≈ 1–2 min.

## 2. Sample clips (so the demo works even if the GPU is slow)
In Colab (has GPU + weights): run `precompute_samples.py` on 2–3 clips; copy the output into `frontend/public/samples/`.

## 3. Frontend on Vercel or Netlify
```bash
cd frontend
cp .env.example .env      # set VITE_API_URL to the Modal URL
npm install && npm run build      # outputs dist/
```
Upload `dist/` to Netlify (drag & drop) or connect the repo on Vercel (framework: Vite, env var `VITE_API_URL`).
Then lock the API to your site: `modal secret`-free way – redeploy with `ALLOWED_ORIGINS=https://your-site.netlify.app modal deploy modal_app.py`.

## Run locally without a GPU
```bash
cd backend && pip install -r requirements-dev.txt
python dev_server.py --fake      # fake detector, tests the API and UI flow
cd ../frontend && npm install && VITE_API_URL=http://127.0.0.1:8000 npm run dev
```
Tests: `python tests/test_pipeline.py`

## Limits
60 s and 500 MB per clip (change in `hockey_core/config.py` and `LIMITS` in `App.jsx`). Results kept on a Modal volume.
