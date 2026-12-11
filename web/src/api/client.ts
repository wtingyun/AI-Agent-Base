const BASE = import.meta.env.VITE_API_BASE ?? "/api";

export async function getJSON<T>(path: string): Promise<T> {
  const resp = await fetch(`${BASE}${path}`, { headers: { Accept: "application/json" } });
  if (!resp.ok) throw new Error(`HTTP ${resp.status} on ${path}`);
  return (await resp.json()) as T;
}