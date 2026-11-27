"""Make the sample clips for the website. Run once where the weights and a GPU are (e.g. Colab).

  python precompute_samples.py weights/best.pt ../frontend/public/samples clip1.mp4 clip2.mp4 clip3.mp4
"""
import json, os, subprocess, sys

from ultralytics import YOLO

from hockey_core import Config, process_video

weights, out_dir, *clips = sys.argv[1:]
os.makedirs(out_dir, exist_ok=True)
model = YOLO(weights)
manifest = []
for path in clips:
    name = os.path.splitext(os.path.basename(path))[0]
    print("processing", name)
    data = process_video(path, model, Config(), lambda s, f: print(f"  {s} {f:.0%}", end="\r"))
    json.dump(data, open(f"{out_dir}/{name}.json", "w"))
    # browsers need H.264 + yuv420p
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", "-an", f"{out_dir}/{name}.mp4"], check=True)
    manifest.append({"name": name, "video": f"/samples/{name}.mp4", "result": f"/samples/{name}.json"})
json.dump(manifest, open(f"{out_dir}/manifest.json", "w"), indent=2)
print("\nwrote", len(manifest), "samples")
