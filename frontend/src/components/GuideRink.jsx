// Small animated rink. Skater A carries the puck; skater B does not.
// Each toggle adds one overlay so people can see what it does.
function Skater({ body, boxColor, on, children }) {
  return (
    <>
      <ellipse cx="0" cy="1" rx="9" ry="2.5" className="fill-black/25" />
      <rect x="-5" y="-16" width="4" height="16" rx="1.5" className={body} />
      <rect x="1" y="-16" width="4" height="16" rx="1.5" className={body} />
      <rect x="-8" y="-30" width="16" height="16" rx="5" className={body} />
      <circle cx="0" cy="-34" r="5" className="fill-amber-200" />
      <rect
        x="-11" y="-40" width="22" height="42" rx="1.5" fill="none" strokeWidth="1.6"
        className={`${boxColor} transition-opacity duration-300 ${on ? "opacity-100" : "opacity-0"}`}
      />
      {children}
    </>
  );
}

export default function GuideRink({ value }) {
  return (
    <svg viewBox="0 0 320 190" role="img" aria-label="Animated rink showing what each toggle draws" className="w-full rounded-lg">
      <rect x="2" y="2" width="316" height="186" rx="40" className="fill-ice stroke-slate-400" strokeWidth="3" />
      <line x1="160" y1="2" x2="160" y2="188" className="stroke-red-400" strokeWidth="3" />
      <circle cx="160" cy="95" r="28" fill="none" className="stroke-sky-400" strokeWidth="2" />
      <line x1="40" y1="8" x2="40" y2="182" className="stroke-red-300" strokeWidth="1.5" />
      <line x1="280" y1="8" x2="280" y2="182" className="stroke-red-300" strokeWidth="1.5" />

      <g className="animate-skate-a motion-reduce:[animation-play-state:paused]">
        <ellipse
          cx="0" cy="0" rx="17" ry="6" strokeWidth="2.5"
          className={`fill-blue-600/30 stroke-blue-600 transition-opacity duration-300 ${value.holder ? "opacity-100" : "opacity-0"}`}
        />
        <Skater body="fill-sky-500" boxColor="stroke-sky-600" on={value.players}>
          <line x1="8" y1="-4" x2="20" y2="1" className="stroke-slate-700" strokeWidth="2" />
          <circle cx="22" cy="0" r="3" className="fill-slate-900" />
          <circle
            cx="22" cy="0" r="8" fill="none" strokeWidth="1.8"
            className={`stroke-yellow-400 transition-opacity duration-300 ${value.puck ? "opacity-100" : "opacity-0"}`}
          />
        </Skater>
      </g>

      <g className="animate-skate-b motion-reduce:[animation-play-state:paused]">
        <Skater body="fill-orange-500" boxColor="stroke-orange-600" on={value.players} />
      </g>

      <text x="160" y="182" textAnchor="middle" className="fill-slate-500 text-[9px]">
        Blue skater has the puck, orange skater does not
      </text>
    </svg>
  );
}
