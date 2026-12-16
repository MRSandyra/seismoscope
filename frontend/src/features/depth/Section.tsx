import { memo, useLayoutEffect, useMemo, useRef, type RefObject } from "react";
import type { Event } from "../../api/client";
import { depthColor, transect, type Point } from "../../geometry/earth";
type Mark = { e: Event; along: number; cross: number; length: number };
const Plot = memo(function Plot({
  marks,
  length,
  lo,
  hi,
  selected,
  select,
  nodes,
}: {
  marks: Mark[];
  length: number;
  lo: number;
  hi: number;
  selected: string | null;
  select: (s: string) => void;
  nodes: RefObject<(SVGCircleElement | null)[]>;
}) {
  const x = (v: number) => 60 + (v / length) * 760,
    y = (v: number) => 25 + ((v - lo) / (hi - lo)) * 215;
  return (
    <svg
      viewBox="0 0 900 290"
      role="img"
      aria-label="Penampang: kedalaman positif ke bawah"
    >
      {[lo, 0, Math.round(hi / 2), hi].map((v, i) => (
        <g key={i}>
          <line x1="60" x2="820" y1={y(v)} y2={y(v)} stroke="#294052" />
          <text
            x="50"
            y={y(v) + 4}
            textAnchor="end"
            fill="#AABAC8"
            fontSize="12"
          >
            {v}
          </text>
        </g>
      ))}
      <text x="60" y="274" fill="#AABAC8" fontSize="12">
        A · 0 km
      </text>
      <text x="820" y="274" textAnchor="end" fill="#AABAC8" fontSize="12">
        B · {length.toFixed(0)} km
      </text>
      <text x="10" y="14" fill="#AABAC8" fontSize="12">
        km ↓
      </text>
      {marks.map((t, i) => (
        <circle
          key={t.e.event_id}
          ref={(node) => {
            nodes.current[i] = node;
          }}
          visibility="hidden"
          cx={x(t.along)}
          cy={y(t.e.depth_km!)}
          r={selected === t.e.event_id ? 8 : 5}
          fill={depthColor(t.e.depth_km)}
          stroke={selected === t.e.event_id ? "white" : "#0b1420"}
          strokeWidth="2"
          onClick={() => select(t.e.event_id)}
        >
          <title>
            {t.e.event_id} · {t.e.depth_km} km
          </title>
        </circle>
      ))}
    </svg>
  );
});
export default function Section({
  events,
  allEvents,
  a,
  b,
  width,
  selected,
  select,
  head,
}: {
  events: Event[];
  allEvents?: Event[];
  a: Point;
  b: Point;
  width: number;
  selected: string | null;
  select: (s: string) => void;
  head: number;
}) {
  const source = allEvents ?? events;
  const projected = useMemo(
    () =>
      source
        .map((e) => ({ ...transect(a, b, [e.longitude, e.latitude]), e }))
        .filter(
          (t) =>
            t.along >= -1e-6 &&
            t.along <= t.length + 1e-6 &&
            Math.abs(t.cross) <= width + 1e-6,
        ),
    [source, a, b, width],
  );
  const marks = useMemo(
    () => projected.filter((t) => t.e.depth_km !== null),
    [projected],
  );
  const length = transect(a, b, b).length,
    lo = useMemo(
      () =>
        Math.floor(
          (Math.min(-10, ...marks.map((t) => t.e.depth_km!)) - 10) / 10,
        ) * 10,
      [marks],
    ),
    hi = useMemo(
      () =>
        Math.ceil(
          (Math.max(100, ...marks.map((t) => t.e.depth_km!)) + 10) / 10,
        ) * 10,
      [marks],
    );
  const nodes = useRef<(SVGCircleElement | null)[]>([]),
    previous = useRef(0),
    previousMarks = useRef(marks);
  let lower = 0,
    upper = marks.length;
  while (lower < upper) {
    const mid = (lower + upper) >>> 1;
    if (Date.parse(marks[mid].e.origin_at) <= head) lower = mid + 1;
    else upper = mid;
  }
  const count = lower;
  useLayoutEffect(() => {
    if (previousMarks.current !== marks) {
      nodes.current.forEach((n, i) =>
        n?.setAttribute("visibility", i < count ? "visible" : "hidden"),
      );
      previousMarks.current = marks;
    } else {
      for (
        let i = Math.min(previous.current, count);
        i < Math.max(previous.current, count);
        i++
      )
        nodes.current[i]?.setAttribute(
          "visibility",
          i < count ? "visible" : "hidden",
        );
    }
    previous.current = count;
  }, [count, marks]);
  const unknown = projected.filter(
    (t) => t.e.depth_km === null && Date.parse(t.e.origin_at) <= head,
  ).length;
  const exaggeration = 215 / (hi - lo) / (760 / length);
  return (
    <section className="section-chart" aria-label="Penampang kedalaman">
      <div className="section-heading">
        <h3>Penampang A–B</h3>
        <span>
          {count} kejadian · {unknown} tanpa kedalaman
        </span>
      </div>
      {marks.length ? (
        <Plot
          marks={marks}
          length={length}
          lo={lo}
          hi={hi}
          selected={selected}
          select={select}
          nodes={nodes}
        />
      ) : (
        <p className="empty">
          Tidak ada kedalaman valid dalam koridor transek ini. Ubah A/B atau
          lebar koridor.
        </p>
      )}
      <p className="map-caption">
        Proyeksi bola lokal terhadap transek · skala vertikal 2D aktual ×
        {exaggeration.toFixed(2)} · kedalaman sumber, positif ke bawah
      </p>
    </section>
  );
}
