import { it, expect } from "vitest";
import { parseFilters } from "../src/state/filters";
const a = "2026-12-01T00:00:00Z",
  b = "2026-12-08T00:00:00Z";
it.each([
  "start=garbage",
  "start=2026-12-01",
  "bbox=142,-12,94,7",
  "min_magnitude=NaN",
  "min_depth_km=1001",
  "include_unknown_depth=maybe",
])("recovers invalid URL %s", (q) => {
  const result = parseFilters(new URLSearchParams(q), a, b);
  expect(result.error).not.toBeNull();
  expect(new URLSearchParams(result.query).get("start")).toBe(a);
});
it("preserves valid offset and explicit unknown flags", () => {
  const q = new URLSearchParams({
    start: "2026-12-01T07:00:00+07:00",
    end: b,
    include_unknown_depth: "false",
  });
  const result = parseFilters(q, a, b);
  expect(result.error).toBeNull();
  expect(new URLSearchParams(result.query).get("include_unknown_depth")).toBe(
    "false",
  );
});
