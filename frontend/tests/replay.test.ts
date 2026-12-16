import { it, expect } from "vitest";
import {
  ordered,
  freeze,
  visible,
  advance,
} from "../src/features/replay/model";
import type { Event, EventSet } from "../src/api/client";
const event = (id: string, t: string) =>
  ({ event_id: id, origin_at: t, version_id: 1 }) as Event;
it("orders tied timestamps by stable ID and freezes all version parameters", () => {
  const events = [
    event("b", "2026-01-01T01:00:00Z"),
    event("a", "2026-01-01T01:00:00Z"),
  ];
  expect(ordered(events).map((e) => e.event_id)).toEqual(["a", "b"]);
  const set = {
    events,
    query: { start: "2026-01-01T00:00:00Z", end: "2026-01-02T00:00:00Z" },
  } as EventSet;
  const frozen = freeze(set);
  events[0].version_id = 2;
  expect(frozen.events[1].version_id).toBe(1);
  expect(
    visible(frozen.events, 0, Date.parse("2026-01-01T00:00:00Z")),
  ).toHaveLength(0);
  expect(
    visible(frozen.events, 0, Date.parse("2026-01-01T01:00:00Z")),
  ).toHaveLength(2);
});
it("caps background deltas and pauses at the end", () => {
  expect(advance(0, 1000, 6, 1e9)).toBe(2160000);
  expect(advance(900, 10, 24, 1000)).toBe(1000);
  expect(advance(5, -1, 1, 100)).toBe(5);
});
