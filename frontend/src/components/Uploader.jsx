import { useRef, useState } from "react";

export default function Uploader({ samples, onFile, onSample, disabled, limits }) {
  const input = useRef(null);
  const [drag, setDrag] = useState(false);
  const pick = (f) => f && onFile(f);
  return (
    <div className="space-y-4">
      <div
        onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
        onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files?.[0]); }}
        className={`rounded-2xl border-2 border-dashed p-8 text-center transition ${drag ? "border-sky-400 bg-sky-400/10" : "border-slate-600"}`}
      >
        <p className="text-slate-200">Drop a hockey clip here</p>
        <p className="mt-1 text-xs text-slate-400">MP4 or MOV, up to {limits.seconds} s and {limits.mb} MB</p>
        <button
          type="button" disabled={disabled} onClick={() => input.current?.click()}
          className="mt-4 rounded-lg bg-sky-500 px-4 py-2 text-sm font-semibold text-white transition hover:bg-sky-400 disabled:opacity-50"
        >
          Choose file
        </button>
        <input ref={input} type="file" accept="video/*" className="hidden" onChange={(e) => pick(e.target.files?.[0])} />
      </div>
      {samples.length > 0 && (
        <div>
          <p className="mb-2 text-sm text-slate-300">Or try a sample clip</p>
          <div className="flex flex-wrap gap-2">
            {samples.map((s) => (
              <button
                key={s.name} type="button" disabled={disabled} onClick={() => onSample(s)}
                className="rounded-lg border border-slate-600 px-3 py-1.5 text-sm text-slate-100 transition hover:border-sky-400 disabled:opacity-50"
              >
                {s.name}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
