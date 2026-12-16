import type { components } from "./generated";
export type Event = components["schemas"]["EventDTO"];
export type EventSet = components["schemas"]["EventsDTO"];
export type Config = components["schemas"]["ConfigDTO"];
export type SourceStatus = components["schemas"]["SourceStatusDTO"];
export type Versions = components["schemas"]["VersionsDTO"];
export async function get<T>(path: string): Promise<T> {
  const r = await fetch("/api/v1/" + path);
  if (!r.ok) {
    const body = await r.json().catch(() => null);
    throw new Error(body?.error?.message ?? `HTTP ${r.status}`);
  }
  return r.json();
}
