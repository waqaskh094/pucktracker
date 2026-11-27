import { useEffect, useRef } from "react";
import { drawFrame } from "../lib/overlay.js";

export default function VideoStage({ src, index, on }) {
  const video = useRef(null);
  const canvas = useRef(null);
  const onRef = useRef(on);
  onRef.current = on;
  const { width, height, fps, frames } = index.data.video;
  const start = index.data.video.start || 0;
  const end = start + frames / fps;

  useEffect(() => {
    const v = video.current, c = canvas.current;
    const ctx = c.getContext("2d");
    let handle = 0, stopped = false;
    const paint = () => {
      if (v.currentTime >= end - 0.02 || v.currentTime < start - 0.02) v.currentTime = start;
      const frame = Math.min(frames - 1, Math.max(0, Math.round((v.currentTime - start) * fps)));
      drawFrame(ctx, index, frame, onRef.current);
    };
    const loop = () => {
      if (stopped) return;
      paint();
      if ("requestVideoFrameCallback" in v) handle = v.requestVideoFrameCallback(loop);
      else handle = requestAnimationFrame(loop);
    };
    loop();
    // repaint when paused and a toggle changes
    const repaint = () => paint();
    v.addEventListener("seeked", repaint);
    v.addEventListener("pause", repaint);
    return () => {
      stopped = true;
      v.removeEventListener("seeked", repaint);
      v.removeEventListener("pause", repaint);
      if ("requestVideoFrameCallback" in v) v.cancelVideoFrameCallback?.(handle);
      else cancelAnimationFrame(handle);
    };
  }, [index, fps, start, end, frames]);

  useEffect(() => {
    const v = video.current;
    if (v && v.paused) drawFrame(canvas.current.getContext("2d"), index, Math.max(0, Math.round((v.currentTime - start) * fps)), on);
  }, [on, index, fps, start]);

  const jumpToStart = () => { video.current.currentTime = start; };

  return (
    <div className="relative w-full overflow-hidden rounded-xl bg-black">
      <video ref={video} src={src} controls playsInline muted autoPlay onLoadedMetadata={jumpToStart} className="block w-full" />
      <canvas ref={canvas} width={width} height={height} className="pointer-events-none absolute inset-0 h-full w-full" />
    </div>
  );
}
