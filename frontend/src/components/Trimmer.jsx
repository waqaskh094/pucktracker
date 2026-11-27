import { useEffect, useRef, useState } from "react";

const MIN_LEN = 1;
const HANDLE_PX = 16;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const fmt = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, "0")}`;

function seekVideo(v, t) {
  return new Promise((resolve) => {
    const done = () => { v.removeEventListener("seeked", done); resolve(); };
    v.addEventListener("seeked", done);
    v.currentTime = t;
  });
}

// Row of frames across the whole clip, drawn once into a canvas.
function Filmstrip({ src, duration }) {
  const canvas = useRef(null);
  useEffect(() => {
    if (!src || !duration) return undefined;
    let dead = false;
    const v = document.createElement("video");
    v.muted = true; v.preload = "auto"; v.src = src;
    (async () => {
      await new Promise((r) => v.addEventListener("loadeddata", r, { once: true }));
      const c = canvas.current;
      if (!c) return;
      const ctx = c.getContext("2d");
      const K = 12, w = c.width / K, ratio = w / c.height;
      for (let i = 0; i < K && !dead; i++) {
        await seekVideo(v, Math.min(duration - 0.05, ((i + 0.5) * duration) / K));
        let sw = v.videoWidth, sh = v.videoHeight, sx = 0, sy = 0;
        if (sw / sh > ratio) { sw = sh * ratio; sx = (v.videoWidth - sw) / 2; } else { sh = sw / ratio; sy = (v.videoHeight - sh) / 2; }
        ctx.drawImage(v, sx, sy, sw, sh, i * w, 0, w, c.height);
      }
    })();
    return () => { dead = true; v.removeAttribute("src"); v.load(); };
  }, [src, duration]);
  return <canvas ref={canvas} width={1560} height={96} className="absolute inset-0 h-full w-full bg-slate-700" />;
}

function Handle({ side }) {
  const pos = side === "left" ? "-left-3 rounded-l-md" : "-right-3 rounded-r-md";
  return (
    <span className={`absolute -top-[3px] -bottom-[3px] z-10 flex w-3 cursor-ew-resize items-center justify-center bg-white ${pos}`}>
      <span className="h-5 w-0.5 rounded-full bg-slate-400" />
    </span>
  );
}

export default function Trimmer({ file, maxSeconds, onConfirm, onCancel }) {
  const video = useRef(null);
  const strip = useRef(null);
  const drag = useRef(null);
  const range = useRef({ start: 0, end: 0 });
  const [src, setSrc] = useState(null);
  const [duration, setDuration] = useState(0);
  const [start, setStart] = useState(0);
  const [end, setEnd] = useState(0);
  const [now, setNow] = useState(0);
  const [playing, setPlaying] = useState(false);
  range.current = { start, end };

  useEffect(() => {
    const url = URL.createObjectURL(file);
    setSrc(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);

  // keep the preview inside the chosen section and move the playhead
  useEffect(() => {
    if (!playing) return undefined;
    let raf = 0;
    const tick = () => {
      const v = video.current, r = range.current;
      if (v.currentTime >= r.end || v.currentTime < r.start) v.currentTime = r.start;
      setNow(v.currentTime);
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [playing]);

  const seek = (t) => { if (video.current) { video.current.currentTime = t; setNow(t); } };

  const onMeta = () => {
    const d = video.current.duration;
    setDuration(d);
    setStart(0);
    setEnd(Math.min(d, maxSeconds));
  };

  const togglePlay = () => {
    const v = video.current;
    if (v.paused) {
      if (v.currentTime < start || v.currentTime >= end) v.currentTime = start;
      v.play();
    } else v.pause();
  };

  const timeAt = (e) => {
    const r = strip.current.getBoundingClientRect();
    return clamp((e.clientX - r.left) / r.width, 0, 1) * duration;
  };

  const onDown = (e) => {
    if (!duration) return;
    const r = strip.current.getBoundingClientRect();
    const t = timeAt(e), tol = (HANDLE_PX / r.width) * duration;
    const dS = Math.abs(t - start), dE = Math.abs(t - end);
    let mode, off = 0;
    if (dS <= tol && dS <= dE) mode = "left";
    else if (dE <= tol) mode = "right";
    else if (t > start && t < end) { mode = "move"; off = t - start; }
    else { mode = "move"; off = (end - start) / 2; }
    drag.current = { mode, off, x: e.clientX, moved: false };
    e.currentTarget.setPointerCapture(e.pointerId);
    if (mode === "move" && !(t > start && t < end)) apply("move", t, off);
  };

  function apply(mode, t, off) {
    const { start: s, end: en } = range.current;
    if (mode === "left") {
      const ns = clamp(t, Math.max(0, en - maxSeconds), en - MIN_LEN);
      setStart(ns); seek(ns);
    } else if (mode === "right") {
      const ne = clamp(t, s + MIN_LEN, Math.min(duration, s + maxSeconds));
      setEnd(ne); seek(Math.max(s, ne - 0.2));
    } else {
      const len = en - s, ns = clamp(t - off, 0, duration - len);
      setStart(ns); setEnd(ns + len); seek(ns);
    }
  }

  const onMove = (e) => {
    const d = drag.current;
    if (!d) return;
    if (Math.abs(e.clientX - d.x) > 3) d.moved = true;
    apply(d.mode, timeAt(e), d.off);
  };

  const onUp = (e) => {
    const d = drag.current;
    drag.current = null;
    if (d && d.mode === "move" && !d.moved) {
      const t = timeAt(e);
      if (t >= range.current.start && t <= range.current.end) seek(t);
    }
  };

  const N = Math.min(240, Math.max(40, Math.round(duration * 2)));
  const step = duration / N || 1;
  const iS = Math.round(start / step);
  const iE = Math.max(iS + 1, Math.round(end / step));
  const iP = clamp(Math.floor(now / step), 0, N - 1);
  const len = end - start;

  return (
    <div className="space-y-4">
      <div className="overflow-hidden rounded-xl bg-black">
        <video ref={video} src={src} muted playsInline onLoadedMetadata={onMeta}
          onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onClick={togglePlay}
          className="mx-auto block max-h-[50vh] w-full cursor-pointer" />
      </div>

      <div className="rounded-xl bg-ink p-4 text-white">
        <div className="mb-3 flex items-center justify-between text-sm">
          <button type="button" onClick={togglePlay} aria-label={playing ? "Pause" : "Play"}
            className="flex h-9 w-9 items-center justify-center rounded-full bg-white text-ink transition-colors hover:bg-slate-200 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-white">
            {playing ? (
              <svg viewBox="0 0 24 24" className="h-4 w-4 fill-current" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1" /><rect x="14" y="5" width="4" height="14" rx="1" /></svg>
            ) : (
              <svg viewBox="0 0 24 24" className="h-4 w-4 fill-current" aria-hidden="true"><path d="M8 5.5v13a1 1 0 0 0 1.5.86l10.5-6.5a1 1 0 0 0 0-1.72L9.5 4.64A1 1 0 0 0 8 5.5Z" /></svg>
            )}
          </button>
          <span className="tabular-nums text-slate-300">{fmt(now)} / {fmt(duration)}</span>
        </div>

        <div className="px-3 pt-3">
          <div ref={strip} onPointerDown={onDown} onPointerMove={onMove} onPointerUp={onUp} onPointerCancel={onUp}
            className="relative h-16 touch-none select-none">
            <Filmstrip src={src} duration={duration} />
            <div className="relative flex h-full">
              {duration > 0 && Array.from({ length: N }, (_, i) => {
                const inSel = i >= iS && i < iE;
                return (
                  <div key={i} className={`relative h-full flex-1 ${inSel ? "border-y-[3px] border-white" : "bg-ink/65"}`}>
                    {i === iS && <Handle side="left" />}
                    {i === iE - 1 && <Handle side="right" />}
                    {i === iP && (
                      <span className="pointer-events-none absolute -top-3 -bottom-2 left-0 z-20 w-0.5 bg-white">
                        <span className="absolute -top-0.5 -left-[5px] h-3 w-3 rounded-sm bg-white" />
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        <p className="mt-4 text-sm text-slate-300">
          {duration > maxSeconds ? `Drag the white frame to choose up to ${maxSeconds} seconds. Drag its edges to shorten it.` : "Drag the edges to choose the part to analyse."}
        </p>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <button type="button" onClick={onCancel}
          className="text-sm font-medium text-muted underline-offset-4 hover:text-ink hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue">
          Choose a different video
        </button>
        <div className="flex items-center gap-4">
          <span className="tabular-nums text-sm text-muted">{fmt(start)} to {fmt(end)}, {Math.round(len)} s</span>
          <button type="button" disabled={!duration} onClick={() => onConfirm({ start, end })}
            className="rounded-lg bg-red px-5 py-2.5 font-medium text-white transition-colors hover:bg-red/90 disabled:opacity-40 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue">
            Analyse {Math.round(len)} seconds
          </button>
        </div>
      </div>
    </div>
  );
}
