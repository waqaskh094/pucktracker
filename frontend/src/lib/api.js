const BASE = (import.meta.env?.VITE_API_URL || "").replace(/\/$/, "");

async function parse(res) {
  const body = await res.json().catch(() => ({}));
  if (!res.ok && res.status !== 202) throw new Error(body.error || `Request failed (${res.status})`);
  return body;
}

export async function startJob(file, start = 0, end = null) {
  const form = new FormData();
  form.append("video", file);
  form.append("start", String(start));
  if (end != null) form.append("end", String(end));
  return (await parse(await fetch(`${BASE}/api/jobs`, { method: "POST", body: form }))).job_id;
}

export const getStatus = async (id) => parse(await fetch(`${BASE}/api/jobs/${id}`));
export const getResult = async (id) => parse(await fetch(`${BASE}/api/jobs/${id}/result`));

export async function loadSamples() {
  try {
    const res = await fetch("/samples/manifest.json");
    return res.ok ? await res.json() : [];
  } catch {
    return [];
  }
}

export async function loadJson(url) {
  const res = await fetch(url);
  if (!res.ok) throw new Error("Could not load the sample result");
  return res.json();
}
