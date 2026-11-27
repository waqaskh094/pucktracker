import { useRef, useState } from "react";

export default function Dropzone({ samples, onFile, onSample, limits }) {
  const input = useRef(null);
  const [over, setOver] = useState(false);
  const pick = (f) => f && onFile(f);
  return (
    <div>
      <div
        onDragOver={(e) => { e.preventDefault(); setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); pick(e.dataTransfer.files?.[0]); }}
        className={`flex flex-col items-center rounded-xl border-2 px-6 py-16 text-center transition-colors ${over ? "border-blue bg-blue/5" : "border-line bg-white"}`}
      >
        <svg viewBox="0 0 24 24" className="mb-4 h-8 w-8 fill-none stroke-ink" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M12 16V4m0 0L7 9m5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3" />
        </svg>
        <p className="font-display text-2xl font-semibold">Drop a video here</p>
        <p className="mt-1 text-sm text-muted">MP4 or MOV up to {limits.mb} MB. You will choose which {limits.seconds} seconds to analyse.</p>
        <button
          type="button" onClick={() => input.current?.click()}
          className="mt-6 rounded-lg bg-red px-5 py-2.5 font-medium text-white transition-colors hover:bg-red/90 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue"
        >
          Choose a file
        </button>
        <input ref={input} type="file" accept="video/*" className="hidden" onChange={(e) => pick(e.target.files?.[0])} />
      </div>

      {samples.length > 0 && (
        <p className="mt-5 flex flex-wrap items-center gap-x-3 gap-y-2 text-sm text-muted">
          No clip to hand? Open a sample:
          {samples.map((s) => (
            <button key={s.name} type="button" onClick={() => onSample(s)}
              className="rounded-md border border-line bg-white px-3 py-1 font-medium text-ink transition-colors hover:border-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue">
              {s.name}
            </button>
          ))}
        </p>
      )}
    </div>
  );
}
