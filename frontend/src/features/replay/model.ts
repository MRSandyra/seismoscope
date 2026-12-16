import type { Event, EventSet } from "../../api/client";
export function ordered(events: Event[]) {
  return [...events].sort(
    (a, b) =>
      Date.parse(a.origin_at) - Date.parse(b.origin_at) ||
      a.event_id.localeCompare(b.event_id, "en"),
  );
}
export function freeze(set: EventSet): EventSet {
  return structuredClone({ ...set, events: ordered(set.events) });
}
export function visible(events: Event[], start: number, head: number) {
  const bound = (time: number, inclusive: boolean) => {
    let lo = 0,
      hi = events.length;
    while (lo < hi) {
      const mid = (lo + hi) >>> 1;
      if (
        Date.parse(events[mid].origin_at) < time ||
        (inclusive && Date.parse(events[mid].origin_at) === time)
      )
        lo = mid + 1;
      else hi = mid;
    }
    return lo;
  };
  return events.slice(bound(start, false), bound(head, true));
}
export function advance(
  head: number,
  delta: number,
  speed: number,
  end: number,
) {
  return Math.min(end, head + Math.max(0, Math.min(delta, 100)) * speed * 3600);
}
