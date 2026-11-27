const ITEMS = [
  { key: "players", label: "Players", hint: "Box on every skater, goalie and referee" },
  { key: "puck", label: "Puck", hint: "Circle on the puck" },
  { key: "holder", label: "Puck carrier", hint: "Ring under the player with the puck" },
];

function Row({ checked, onChange, label, hint, bold }) {
  return (
    <button type="button" role="switch" aria-checked={checked} onClick={() => onChange(!checked)}
      className="flex w-full items-center justify-between gap-4 py-3 text-left focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue">
      <span>
        <span className={`block ${bold ? "font-semibold" : "font-medium"}`}>{label}</span>
        {hint && <span className="block text-sm text-muted">{hint}</span>}
      </span>
      <span className={`relative h-6 w-11 shrink-0 rounded-full transition-colors ${checked ? "bg-blue" : "bg-line"}`}>
        <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow-sm transition-all ${checked ? "left-[22px]" : "left-0.5"}`} />
      </span>
    </button>
  );
}

export default function Toggles({ value, onChange }) {
  const all = ITEMS.every((i) => value[i.key]);
  const setAll = (on) => onChange(Object.fromEntries(ITEMS.map((i) => [i.key, on])));
  return (
    <div className="divide-y divide-line">
      <Row bold label="Show everything" checked={all} onChange={setAll} />
      {ITEMS.map((i) => (
        <Row key={i.key} label={i.label} hint={i.hint} checked={value[i.key]} onChange={(v) => onChange({ ...value, [i.key]: v })} />
      ))}
    </div>
  );
}
