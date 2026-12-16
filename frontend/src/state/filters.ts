const fields = [
  "start",
  "end",
  "bbox",
  "min_magnitude",
  "min_depth_km",
  "max_depth_km",
  "include_unknown_depth",
  "include_unknown_magnitude",
];
export function parseFilters(
  input: URLSearchParams,
  start: string,
  end: string,
) {
  const q = new URLSearchParams();
  q.set("start", input.get("start") ?? start);
  q.set("end", input.get("end") ?? end);
  for (const k of fields.slice(2)) if (input.has(k)) q.set(k, input.get(k)!);
  const instant = (s: string) =>
    /T.*(Z|[+-]\d{2}:\d{2})$/.test(s) && Number.isFinite(Date.parse(s));
  const st = q.get("start")!,
    en = q.get("end")!;
  let valid =
    instant(st) &&
    instant(en) &&
    Date.parse(st) < Date.parse(en) &&
    Date.parse(en) - Date.parse(st) <= 366 * 864e5;
  const bbox = (q.get("bbox") ?? "94,-12,142,7").split(",").map(Number);
  valid =
    valid &&
    bbox.length === 4 &&
    bbox.every(Number.isFinite) &&
    bbox[0] >= 94 &&
    bbox[0] < bbox[2] &&
    bbox[2] <= 142 &&
    bbox[1] >= -12 &&
    bbox[1] < bbox[3] &&
    bbox[3] <= 7;
  const mag = Number(q.get("min_magnitude") ?? 3.5);
  valid = valid && Number.isFinite(mag) && mag >= 3.5;
  const lo = q.has("min_depth_km") ? Number(q.get("min_depth_km")) : null,
    hi = q.has("max_depth_km") ? Number(q.get("max_depth_km")) : null;
  for (const d of [lo, hi])
    valid =
      valid && (d === null || (Number.isFinite(d) && d >= -100 && d <= 1000));
  valid = valid && (lo === null || hi === null || lo <= hi);
  for (const flag of ["include_unknown_depth", "include_unknown_magnitude"])
    valid = valid && (!q.has(flag) || ["true", "false"].includes(q.get(flag)!));
  return valid
    ? { query: q.toString(), error: null }
    : {
        query: new URLSearchParams({ start, end }).toString(),
        error: "Filter URL tidak valid; menggunakan rentang default yang aman.",
      };
}
