import { useEffect, useRef, useState } from "react";
import Dropzone from "./components/Dropzone.jsx";
import GuideRink from "./components/GuideRink.jsx";
import Toggles from "./components/Toggles.jsx";
import Trimmer from "./components/Trimmer.jsx";
import VideoStage from "./components/VideoStage.jsx";
import { getResult, getStatus, loadJson, loadSamples, startJob } from "./lib/api.js";
import { buildIndex } from "./lib/frames.js";

const LIMITS = { seconds: 60, mb: 500 };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function Logo() {
  return (
    <svg viewBox="0 0 24 24" className="h-6 w-6" aria-hidden="true">
      <path d="M3 10v5c0 2.2 4 4 9 4s9-1.8 9-4v-5" className="fill-ink" />
      <ellipse cx="12" cy="10" rx="9" ry="4" className="fill-ink stroke-ice" strokeWidth="1" />
    </svg>
  );
}

export default function App() {
  const [samples, setSamples] = useState([]);
  const [on, setOn] = useState({ players: true, puck: true, holder: true });
  const [phase, setPhase] = useState({ kind: "idle" }); // idle | working | error
  const [picked, setPicked] = useState(null); // file waiting to be trimmed
  const [session, setSession] = useState(null); // { src, index }
  const cancel = useRef(false);

  useEffect(() => { loadSamples().then(setSamples); return () => { cancel.current = true; }; }, []);

  const fail = (e) => { setPicked(null); setPhase({ kind: "error", message: e.message || String(e) }); };

  function handleFile(file) {
    if (file.size > LIMITS.mb * 1024 * 1024) return fail(new Error(`That file is over ${LIMITS.mb} MB. Choose a smaller one.`));
    setPhase({ kind: "idle" });
    setPicked(file);
  }

  async function analyse({ start, end }) {
    const file = picked;
    cancel.current = false;
    setPicked(null);
    setPhase({ kind: "working", stage: "Uploading", progress: 0 });
    try {
      const id = await startJob(file, start, end);
      for (;;) {
        await sleep(1500);
        if (cancel.current) return;
        const st = await getStatus(id);
        if (st.state === "error") throw new Error(st.error || "Processing failed");
        if (st.state === "done") break;
        setPhase({ kind: "working", stage: st.stage || "Waiting for a GPU", progress: st.progress || 0 });
      }
      const data = await getResult(id);
      setSession({ src: URL.createObjectURL(file), index: buildIndex(data) });
      setPhase({ kind: "idle" });
    } catch (e) { fail(e); }
  }

  async function handleSample(s) {
    setPhase({ kind: "working", stage: "Opening sample", progress: 0.5 });
    try {
      const data = await loadJson(s.result);
      setSession({ src: s.video, index: buildIndex(data) });
      setPhase({ kind: "idle" });
    } catch (e) { fail(e); }
  }

  const reset = () => { setSession(null); setPicked(null); setPhase({ kind: "idle" }); };
  const pct = Math.round((phase.progress || 0) * 100);
  const stats = session?.index.data.stats;

  return (
    <div className="min-h-screen">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <span className="flex items-center gap-2 font-display text-xl font-bold tracking-wide"><Logo />Hockey Tracker</span>
        {session && (
          <button type="button" onClick={reset}
            className="rounded-lg border border-line bg-white px-4 py-2 text-sm font-medium transition-colors hover:border-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue">
            New video
          </button>
        )}
      </header>

      <main className="mx-auto max-w-6xl px-6 pb-16">
        {session ? (
          <div className="grid gap-8 lg:grid-cols-[1fr_320px]">
            <section>
              <VideoStage src={session.src} index={session.index} on={on} />
              <p className="mt-3 text-sm text-muted">
                {Math.round(stats.frames / session.index.data.video.fps)} seconds analysed. The puck was found in {stats.puck_frames_pct}% of frames and {stats.final_tracks} people were tracked.
              </p>
            </section>
            <aside className="h-fit rounded-xl border border-line bg-white p-5">
              <h2 className="font-display text-2xl font-semibold">Show on video</h2>
              <Toggles value={on} onChange={setOn} />
              <div className="mt-4"><GuideRink value={on} /></div>
            </aside>
          </div>
        ) : (
          <div className="mx-auto max-w-3xl">
            {!picked && phase.kind !== "working" && (
              <div className="mb-8">
                <h1 className="font-display text-5xl font-bold leading-none sm:text-6xl">Find the puck and every player in a hockey video.</h1>
                <p className="mt-4 max-w-xl text-lg text-muted">Upload a clip, choose up to a minute of it, and get boxes on the players, a circle on the puck and a ring under whoever has it.</p>
              </div>
            )}

            {phase.kind === "error" && (
              <div role="alert" className="mb-6 flex items-start justify-between gap-4 rounded-lg border-l-4 border-red bg-white p-4 text-sm">
                <span>{phase.message}</span>
                <button type="button" onClick={() => setPhase({ kind: "idle" })} className="shrink-0 font-medium underline underline-offset-4">Dismiss</button>
              </div>
            )}

            {phase.kind === "working" ? (
              <div role="status" className="rounded-xl border border-line bg-white p-8">
                <p className="font-display text-3xl font-semibold">{phase.stage}</p>
                <progress value={pct} max="100"
                  className="mt-5 h-1.5 w-full overflow-hidden rounded-full [&::-webkit-progress-bar]:bg-line [&::-webkit-progress-value]:bg-ink [&::-moz-progress-bar]:bg-ink" />
                <p className="mt-3 text-sm text-muted">{pct}%. The first video after a quiet period takes about a minute longer while the GPU starts.</p>
              </div>
            ) : picked ? (
              <Trimmer file={picked} maxSeconds={LIMITS.seconds} onConfirm={analyse} onCancel={() => setPicked(null)} />
            ) : (
              <Dropzone samples={samples} onFile={handleFile} onSample={handleSample} limits={LIMITS} />
            )}
          </div>
        )}
      </main>
    </div>
  );
}
