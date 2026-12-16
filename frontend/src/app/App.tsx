import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  get,
  type Config,
  type EventSet,
  type Event,
  type SourceStatus,
  type Versions,
} from "../api/client";
import Visualization, { Map2D } from "../features/globe/Visualization";
import Section from "../features/depth/Section";
import { advance, freeze, visible } from "../features/replay/model";
import {
  depthColor,
  transect,
  validateTransect,
  type Point,
} from "../geometry/earth";
import { useUI } from "../state/ui";
import { parseFilters } from "../state/filters";

const formatters = new Map<string, Intl.DateTimeFormat>();
const fmt = (value: string, zone: string) => {
  if (!formatters.has(zone))
    formatters.set(
      zone,
      new Intl.DateTimeFormat("id-ID", {
        dateStyle: "medium",
        timeStyle: "medium",
        timeZone: zone,
      }),
    );
  return formatters.get(zone)!.format(new Date(value));
};
const dateISO = (n: number) => new Date(n).toISOString();
const legends: [[number | null, string], ...[number | null, string][]] = [
  [-1, "<0 km"],
  [0, "0–<70 km"],
  [70, "70–<300 km"],
  [300, "≥300 km"],
  [null, "Tidak tersedia"],
];
function Detail({
  event,
  zone,
  dataset,
}: {
  event: Event | undefined;
  zone: string;
  dataset: string;
}) {
  const [history, setHistory] = useState(false);
  const detail = useQuery({
    queryKey: ["detail", dataset, event?.event_id, event?.version_id],
    queryFn: () =>
      get<Event>(
        `events/${encodeURIComponent(event!.event_id)}?version_id=${event!.version_id}`,
      ),
    enabled: !!event,
  });
  const versions = useQuery({
    queryKey: ["versions", dataset, event?.event_id],
    queryFn: () =>
      get<Versions>(`events/${encodeURIComponent(event!.event_id)}/versions`),
    enabled: !!event && history,
  });
  const e = detail.data ?? event;
  if (!e)
    return (
      <section className="detail">
        <h2>Detail kejadian</h2>
        <p>Pilih titik pada visualisasi atau kejadian di daftar.</p>
      </section>
    );
  return (
    <section className="detail">
      <div className="detail-heading">
        <h2>Detail kejadian</h2>
        <span className="dot" style={{ background: depthColor(e.depth_km) }} />
      </div>
      <p className="event-id">
        {e.event_id} · versi {e.version_id}
      </p>
      <h3 className="place">{e.place ?? "Lokasi tidak tersedia"}</h3>
      <div className="measurements">
        <div>
          <strong>{e.magnitude ?? "—"}</strong>
          <span>Magnitudo · {e.magnitude_type ?? "skala tidak tersedia"}</span>
        </div>
        <div>
          <strong>
            {e.depth_km?.toFixed(1) ?? "—"}
            <small> km</small>
          </strong>
          <span>Kedalaman</span>
        </div>
      </div>
      <dl>
        <dt>Koordinat</dt>
        <dd>
          {e.latitude.toFixed(4)}°, {e.longitude.toFixed(4)}°
        </dd>
        <dt>Gempa terjadi · {zone === "UTC" ? "UTC" : "WIB"}</dt>
        <dd>
          <time dateTime={e.origin_at}>{fmt(e.origin_at, zone)}</time>
        </dd>
        <dt>Diperbarui sumber</dt>
        <dd>
          <time dateTime={e.source_updated_at}>
            {fmt(e.source_updated_at, zone)}
          </time>
        </dd>
        <dt>Review sumber</dt>
        <dd>
          {e.review_status ?? "Tidak tersedia"}
          {e.review_status === "reviewed" && " · dapat direvisi"}
        </dd>
        <dt>Diamati aplikasi</dt>
        <dd>
          <time dateTime={e.observed_at}>{fmt(e.observed_at, zone)}</time>
        </dd>
      </dl>
      {e.is_deleted && (
        <p className="notice">Sumber menandai kejadian dihapus.</p>
      )}
      {e.unresolved_conflict && (
        <p className="notice">
          Konflik timestamp belum terselesaikan; current dipertahankan.
        </p>
      )}
      {e.source_url && (
        <a
          className="source-link"
          href={e.source_url}
          target="_blank"
          rel="noopener noreferrer"
        >
          Buka kejadian di USGS ↗
        </a>
      )}
      <button
        className="history-toggle"
        onClick={() => setHistory((v) => !v)}
        aria-expanded={history}
      >
        Riwayat versi diamati <span>{history ? "Tutup" : "Lihat"}</span>
      </button>
      {history && (
        <div className="history">
          <p>
            Versi yang diamati aplikasi sejak {fmt(e.first_observed_at, zone)}.
          </p>
          <p>
            {e.parameter_revision_count} parameter · {e.status_revision_count}{" "}
            status · {e.metadata_revision_count} metadata
          </p>
          {versions.isPending ? (
            <p>Memuat riwayat…</p>
          ) : versions.error ? (
            <p role="alert">{versions.error.message}</p>
          ) : (
            <ol>
              {versions.data?.versions.map((v) => (
                <li key={v.version_id}>
                  <strong>
                    {v.change_kind === "initial" ? "Impor awal" : v.change_kind}
                  </strong>{" "}
                  · v{v.version_id}
                  <br />
                  <time dateTime={v.observed_at}>
                    {fmt(v.observed_at, zone)}
                  </time>
                  {v.changed_fields.length > 0 && (
                    <p>Berubah: {v.changed_fields.join(", ")}</p>
                  )}
                </li>
              ))}
            </ol>
          )}
          <p className="muted">
            Impor awal bukan riwayat lengkap publikasi USGS. Perubahan antarpoll
            mungkin tidak teramati.
          </p>
        </div>
      )}
      {detail.error && (
        <p role="alert">
          Detail versi gagal dimuat: {detail.error.message}. Parameter snapshot
          tetap ditampilkan.
        </p>
      )}
    </section>
  );
}

function Workspace({ config }: { config: Config }) {
  const params = new URLSearchParams(location.search);
  const initialEnd = config.capture_end ?? dateISO(Date.now()),
    initialStart = dateISO(Date.parse(initialEnd) - 7 * 864e5);
  const [initialFilter] = useState(() =>
    parseFilters(params, initialStart, initialEnd),
  );
  const [filter, setFilter] = useState(initialFilter.query);
  const query = useQuery({
    queryKey: ["events", config.dataset_id, filter],
    queryFn: () => get<EventSet>(`events?${filter}`),
    refetchInterval: config.mode === "live" ? 30000 : false,
  });
  const status = useQuery({
    queryKey: ["status", config.dataset_id],
    queryFn: () => get<SourceStatus>("source-status"),
    refetchInterval: 30000,
  });
  const [snapshot, setSnapshot] = useState<EventSet | null>(null);
  const [listPage, setListPage] = useState(0);
  const [locked, setLocked] = useState(false),
    [playing, setPlaying] = useState(false),
    [head, setHead] = useState(0),
    [speed, setSpeed] = useState(6);
  const [showFilters, setShowFilters] = useState(false),
    [showStatus, setShowStatus] = useState(false);
  const [view, setView] = useState(
    params.get("view") === "depth"
      ? "depth"
      : params.get("view") === "map"
        ? "map"
        : "globe",
  );
  const [lines, setLines] = useState<Point[][]>([]);
  const [a, setA] = useState<Point>([105, -6]),
    [b, setB] = useState<Point>([115, -10]),
    [width, setWidth] = useState(150),
    [exaggeration, setExaggeration] = useState(1);
  const [pickMode, setPickMode] = useState<string | null>(null),
    [message, setMessage] = useState(initialFilter.error ?? "");
  const { selected, select, timezone, setTimezone } = useUI();
  const form = useRef<HTMLFormElement>(null);
  const start = snapshot ? Date.parse(snapshot.query.start) : 0,
    end = snapshot ? Date.parse(snapshot.query.end) : 0;
  useEffect(() => {
    fetch("/reference/coastline.json")
      .then((r) => r.json())
      .then(setLines)
      .catch(() =>
        setMessage(
          "Garis pantai gagal dimuat; koordinat dan daftar tetap tersedia.",
        ),
      );
  }, []);
  useEffect(() => {
    if (query.data && !locked) {
      setSnapshot(freeze(query.data));
      setHead(Date.parse(query.data.query.end));
    }
  }, [query.data, locked]);
  useEffect(() => {
    const url = new URL(location.href);
    for (const [k, v] of new URLSearchParams(filter))
      url.searchParams.set(k, v);
    url.searchParams.set("view", view);
    url.searchParams.set("timezone", timezone);
    url.searchParams.set("transect_a", a.join(","));
    url.searchParams.set("transect_b", b.join(","));
    url.searchParams.set("half_width", String(width));
    if (selected) url.searchParams.set("selected", selected);
    else url.searchParams.delete("selected");
    history.replaceState(null, "", url);
  }, [filter, view, timezone, a, b, width, selected]);
  useEffect(() => {
    if (!playing) return;
    let raf = 0,
      prev = performance.now();
    const tick = (now: number) => {
      const delta = now - prev;
      setHead((h) => {
        const next = advance(h, delta, speed, end);
        if (next === end) setPlaying(false);
        return next;
      });
      prev = now;
      raf = requestAnimationFrame(tick);
    };
    const hidden = () => {
      if (document.hidden) setPlaying(false);
    };
    document.addEventListener("visibilitychange", hidden);
    raf = requestAnimationFrame(tick);
    return () => {
      cancelAnimationFrame(raf);
      document.removeEventListener("visibilitychange", hidden);
    };
  }, [playing, speed, end]);
  useEffect(() => {
    for (const key of ["transect_a", "transect_b", "half_width"]) {
      if (!params.has(key)) continue;
      const aa = (params.get("transect_a") ?? "105,-6")
          .split(",")
          .map(Number) as Point,
        bb = (params.get("transect_b") ?? "115,-10")
          .split(",")
          .map(Number) as Point,
        ww = Number(params.get("half_width") ?? 150);
      if (validateTransect(aa, bb, ww)) {
        setA(aa);
        setB(bb);
        setWidth(ww);
      } else setMessage("Transek URL tidak valid; menggunakan default aman.");
      break;
    }
  }, []);
  const events = snapshot
    ? locked
      ? visible(snapshot.events, start, head)
      : snapshot.events
    : [];
  const active = snapshot?.events.find((e) => e.event_id === selected);
  const lastListPage = Math.max(0, Math.ceil(events.length / 100) - 1);
  const effectiveListPage = Math.min(listPage, lastListPage);
  useEffect(() => {
    setListPage((p) => Math.min(p, lastListPage));
  }, [lastListPage]);
  const fullDepth = useMemo(
    () =>
      snapshot?.events.filter((e) => {
        const t = transect(a, b, [e.longitude, e.latitude]);
        return (
          e.depth_km !== null &&
          t.along >= -1e-6 &&
          t.along <= t.length + 1e-6 &&
          Math.abs(t.cross) <= width + 1e-6
        );
      }) ?? [],
    [snapshot, a, b, width],
  );
  const depthEvents = locked ? visible(fullDepth, start, head) : fullDepth;
  const changed = locked && query.data?.snapshot_id !== snapshot?.snapshot_id;
  function apply(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const fd = new FormData(e.currentTarget),
      q = new URLSearchParams();
    for (const [k, v] of fd) if (String(v).trim()) q.set(k, String(v));
    for (const k of ["include_unknown_magnitude", "include_unknown_depth"])
      q.set(k, fd.has(k) ? "true" : "false");
    const parsed = parseFilters(q, initialStart, initialEnd);
    if (parsed.error) {
      setMessage(
        "Filter tidak valid. Periksa waktu dengan offset/Z, bbox, magnitudo, dan rentang kedalaman.",
      );
      return;
    }
    setPlaying(false);
    setLocked(false);
    setFilter(parsed.query);
    setListPage(0);
    setMessage("");
  }
  function pick(point: Point) {
    const nextA = pickMode === "A" ? point : a,
      nextB = pickMode === "B" ? point : b;
    if (validateTransect(nextA, nextB, width)) {
      setA(nextA);
      setB(nextB);
      setPickMode(null);
      setMessage("");
    } else
      setMessage(
        "Endpoint harus dalam wilayah studi dan jarak A–B 50–3000 km.",
      );
  }
  const props = {
    events,
    playing,
    allEvents: snapshot?.events,
    selected,
    select,
    lines,
    a,
    b,
    width,
    pick,
    pickMode,
    exaggeration,
  };
  return (
    <>
      <header className="app-header">
        <a className="brand" href="/" aria-label="SeismoScope beranda">
          <svg viewBox="0 0 32 32" aria-hidden="true">
            <circle cx="16" cy="16" r="13" />
            <path d="M2 17h7l3-7 5 13 4-8h9" />
          </svg>
          <span>
            Seismo<span className="brand-light">Scope</span>
          </span>
        </a>
        <span className="badge">
          {config.mode === "demo" ? "Snapshot" : "Live"}
        </span>
        <button
          className="status-button"
          onClick={() => setShowStatus((v) => !v)}
          aria-expanded={showStatus}
        >
          <span className="status-dot" />
          {status.data?.status ?? "Memeriksa sumber"}
        </button>
        <label className="zone-label">
          Zona waktu
          <select
            value={timezone}
            onChange={(e) => setTimezone(e.target.value)}
          >
            <option value="Asia/Jakarta">WIB</option>
            <option value="UTC">UTC</option>
          </select>
        </label>
      </header>
      <main>
        <div className="intro">
          <div>
            <h1>Indonesia dan sekitarnya</h1>
            <p>Jelajahi gempa berdasarkan waktu, lokasi, dan kedalaman.</p>
          </div>
          <button
            className={showFilters ? "active" : ""}
            onClick={() => setShowFilters((v) => !v)}
            aria-expanded={showFilters}
          >
            Filter kejadian
          </button>
        </div>
        {showStatus && (
          <section className="source-panel">
            <h2>Status sumber USGS</h2>
            {status.data ? (
              <>
                <p>
                  <strong>{status.data.status}</strong> · Kualitas:{" "}
                  {status.data.quality} · {status.data.event_count} kejadian
                  tersimpan
                </p>
                <dl>
                  {[
                    ["Snapshot", config.snapshot_at],
                    ["Diperiksa", status.data.last_checked_at],
                    ["Feed dibuat", status.data.source_generated_at],
                    ["Ingest lengkap", status.data.last_complete_ingest_at],
                    ["Heartbeat worker", status.data.heartbeat_at],
                  ].map(([label, value]) => (
                    <div key={label}>
                      <dt>{label}</dt>
                      <dd>
                        {value ? (
                          <time dateTime={value}>{fmt(value, timezone)}</time>
                        ) : (
                          "Belum tersedia"
                        )}
                      </dd>
                    </div>
                  ))}
                </dl>
                <p>
                  Coverage: {status.data.coverage.status} · akuisisi M≥3.5 ·
                  bbox 94, −12, 142, 7.
                </p>
                {status.data.bootstrap_cursor && (
                  <p>
                    Impor historis: {status.data.bootstrap_cursor} /{" "}
                    {status.data.bootstrap_end}
                  </p>
                )}
                {status.data.error_code && (
                  <p role="alert">
                    Error terakhir: {status.data.error_code}. Data yang telah
                    diimpor tetap tersedia.
                  </p>
                )}
              </>
            ) : (
              <p>{status.error?.message ?? "Memuat status…"}</p>
            )}
            <p className="muted">
              Coverage adalah kelengkapan query dalam scope, bukan seluruh gempa
              yang secara fisik terjadi.{" "}
              {config.mode === "demo"
                ? "Snapshot tidak diperbarui otomatis."
                : locked
                  ? "Replay dibekukan; muat ulang untuk menerima perubahan."
                  : "Data impor diperiksa setiap 30 detik."}
            </p>
          </section>
        )}
        {showFilters && (
          <form className="filters" onSubmit={apply} ref={form}>
            <label>
              Awal · ISO8601
              <input
                name="start"
                defaultValue={new URLSearchParams(filter).get("start")!}
                required
              />
            </label>
            <label>
              Akhir eksklusif · ISO8601
              <input
                name="end"
                defaultValue={new URLSearchParams(filter).get("end")!}
                required
              />
            </label>
            <label>
              Minimum magnitudo
              <input
                type="number"
                name="min_magnitude"
                min="3.5"
                step="0.1"
                defaultValue={
                  new URLSearchParams(filter).get("min_magnitude") ?? "3.5"
                }
              />
            </label>
            <label>
              Bbox · west,south,east,north
              <input
                name="bbox"
                defaultValue={
                  new URLSearchParams(filter).get("bbox") ?? "94,-12,142,7"
                }
              />
            </label>
            <label>
              Minimum kedalaman · km
              <input
                name="min_depth_km"
                type="number"
                min="-100"
                max="1000"
                defaultValue={
                  new URLSearchParams(filter).get("min_depth_km") ?? ""
                }
              />
            </label>
            <label>
              Maksimum kedalaman · km
              <input
                name="max_depth_km"
                type="number"
                min="-100"
                max="1000"
                defaultValue={
                  new URLSearchParams(filter).get("max_depth_km") ?? ""
                }
              />
            </label>
            <label className="check">
              <input
                name="include_unknown_magnitude"
                type="checkbox"
                defaultChecked={
                  new URLSearchParams(filter).get(
                    "include_unknown_magnitude",
                  ) === "true"
                }
              />
              Sertakan magnitudo tidak tersedia
            </label>
            <label className="check">
              <input
                name="include_unknown_depth"
                type="checkbox"
                defaultChecked={
                  new URLSearchParams(filter).get("include_unknown_depth") !==
                  "false"
                }
              />
              Sertakan kedalaman tidak tersedia
            </label>
            <button type="submit">Terapkan filter</button>
          </form>
        )}
        {message && (
          <p className="notice" role="alert">
            {message}
          </p>
        )}
        {query.error && (
          <p className="notice" role="alert">
            {query.error.message}{" "}
            {snapshot
              ? "Hasil sebelumnya tetap ditampilkan dengan rentang sebelumnya."
              : ""}
            <button onClick={() => query.refetch()}>Coba lagi</button>
            <button
              onClick={() => {
                setFilter(
                  new URLSearchParams({
                    start: initialStart,
                    end: initialEnd,
                  }).toString(),
                );
                setLocked(false);
              }}
            >
              Reset filter
            </button>
          </p>
        )}
        {query.isPending && !snapshot && (
          <p role="status">Memuat katalog yang telah diimpor…</p>
        )}
        {changed && (
          <p className="notice">
            Data baru tersedia.{" "}
            <button
              onClick={() => {
                setPlaying(false);
                setLocked(false);
              }}
            >
              Muat ulang data
            </button>
          </p>
        )}
        <div className="workspace">
          <section className="visual-panel">
            <div className="visual-toolbar">
              <nav aria-label="Tampilan visualisasi">
                {[
                  ["globe", "Globe 3D"],
                  ["depth", "Kedalaman"],
                  ["map", "Peta 2D"],
                ].map(([id, label]) => (
                  <button
                    key={id}
                    aria-pressed={view === id}
                    className={view === id ? "active" : ""}
                    onClick={() => setView(id)}
                  >
                    {label}
                  </button>
                ))}
              </nav>
              <span>
                {events.length} / {snapshot?.count ?? 0} kejadian
              </span>
            </div>
            {view === "depth" && (
              <form
                className="transect"
                onSubmit={(e) => {
                  e.preventDefault();
                  const d = new FormData(e.currentTarget),
                    aa = [
                      Number(d.get("alon")),
                      Number(d.get("alat")),
                    ] as Point,
                    bb = [
                      Number(d.get("blon")),
                      Number(d.get("blat")),
                    ] as Point,
                    w = Number(d.get("width"));
                  if (validateTransect(aa, bb, w)) {
                    setA(aa);
                    setB(bb);
                    setWidth(w);
                    setMessage("");
                  } else
                    setMessage(
                      "Transek tidak valid. A/B dalam bbox, jarak 50–3000 km, half-width 25–500 km.",
                    );
                }}
                key={`${a}-${b}-${width}`}
              >
                <label>
                  A bujur
                  <input
                    name="alon"
                    type="number"
                    step="any"
                    defaultValue={a[0]}
                  />
                </label>
                <label>
                  A lintang
                  <input
                    name="alat"
                    type="number"
                    step="any"
                    defaultValue={a[1]}
                  />
                </label>
                <label>
                  B bujur
                  <input
                    name="blon"
                    type="number"
                    step="any"
                    defaultValue={b[0]}
                  />
                </label>
                <label>
                  B lintang
                  <input
                    name="blat"
                    type="number"
                    step="any"
                    defaultValue={b[1]}
                  />
                </label>
                <label>
                  Half-width km
                  <input
                    name="width"
                    type="number"
                    min="25"
                    max="500"
                    defaultValue={width}
                  />
                </label>
                <button>Ubah transek</button>
                <label>
                  Vertikal 3D
                  <select
                    value={exaggeration}
                    onChange={(e) => setExaggeration(Number(e.target.value))}
                  >
                    {[1, 2, 5].map((n) => (
                      <option key={n} value={n}>
                        ×{n}
                      </option>
                    ))}
                  </select>
                </label>
              </form>
            )}
            {view === "depth" && (
              <div className="pick-controls">
                <button
                  type="button"
                  onClick={() => {
                    setPickMode("A");
                    setView("map");
                  }}
                >
                  Pilih A di peta
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setPickMode("B");
                    setView("map");
                  }}
                >
                  Pilih B di peta
                </button>
                <span>
                  Koridor ±{width} km · contoh eksplorasi, bukan garis patahan
                </span>
              </div>
            )}
            {pickMode && (
              <p className="notice">
                Klik peta untuk endpoint {pickMode}.{" "}
                <button onClick={() => setPickMode(null)}>Batal</button>
              </p>
            )}
            {view === "map" ? (
              <Map2D {...props} />
            ) : (
              <Visualization
                key={view}
                {...props}
                depth={view === "depth"}
                allEvents={view === "depth" ? fullDepth : snapshot?.events}
                events={view === "depth" ? depthEvents : events}
              />
            )}
            <div className="legend" aria-label="Legenda kedalaman">
              {legends.map(([d, label]) => (
                <span key={label}>
                  <i style={{ background: depthColor(d) }} />
                  {label}
                </span>
              ))}
            </div>
            {view === "depth" && (
              <Section {...props} head={locked ? head : end} />
            )}
            <div className="replay">
              <div className="replay-title">
                <h2>Urutan kejadian</h2>
                <span>Parameter dari snapshot yang dipilih</span>
              </div>
              <div className="replay-controls">
                <button
                  className="play"
                  disabled={!snapshot || !snapshot.count}
                  onClick={() => {
                    if (!locked) {
                      setLocked(true);
                      setHead(start);
                    } else if (head >= end) setHead(start);
                    setPlaying((v) => !v);
                  }}
                >
                  {playing ? "Jeda" : "Putar"}
                </button>
                <label className="scrubber">
                  Waktu replay
                  <input
                    aria-label="Waktu replay"
                    aria-valuetext={
                      head
                        ? `${fmt(dateISO(head), timezone)} ${timezone === "UTC" ? "UTC" : "WIB"}`
                        : "Belum ada waktu replay"
                    }
                    type="range"
                    min={start}
                    max={end || 1}
                    step="1"
                    value={head}
                    disabled={!snapshot}
                    onChange={(e) => {
                      setLocked(true);
                      setPlaying(false);
                      setHead(Number(e.target.value));
                    }}
                  />
                </label>
                <label>
                  Kecepatan
                  <select
                    value={speed}
                    onChange={(e) => setSpeed(Number(e.target.value))}
                  >
                    {[1, 6, 24].map((n) => (
                      <option key={n} value={n}>
                        {n} jam/detik
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  onClick={() => {
                    setPlaying(false);
                    setLocked(true);
                    setHead(start);
                  }}
                >
                  Ulang
                </button>
              </div>
              <div className="replay-range">
                <time>{start ? fmt(dateISO(start), timezone) : "—"}</time>
                <strong>
                  {head ? fmt(dateISO(head), timezone) : "—"}{" "}
                  {timezone === "UTC" ? "UTC" : "WIB"}
                </strong>
                <time>{end ? fmt(dateISO(end), timezone) : "—"}</time>
              </div>
              {snapshot && (
                <p className="snapshot-note">
                  Coverage {snapshot.coverage.status} · snapshot{" "}
                  {snapshot.snapshot_id.slice(0, 12)} · M≥
                  {snapshot.query.min_magnitude}
                  {locked ? " · dibekukan" : ""}
                </p>
              )}
            </div>
          </section>
          <aside>
            <Detail
              key={active?.event_id ?? "none"}
              event={active}
              zone={timezone}
              dataset={config.dataset_id}
            />
            <section className="event-list">
              <div className="list-heading">
                <h2>Daftar kejadian</h2>
                <span>{events.length}</span>
              </div>
              {events.length ? (
                <ol>
                  {[...events]
                    .reverse()
                    .slice(
                      effectiveListPage * 100,
                      (effectiveListPage + 1) * 100,
                    )
                    .map((e) => (
                      <li key={e.event_id}>
                        <button
                          onClick={() => select(e.event_id)}
                          aria-pressed={selected === e.event_id}
                        >
                          <span
                            className="magnitude"
                            style={{ color: depthColor(e.depth_km) }}
                          >
                            M {e.magnitude ?? "—"}
                          </span>
                          <span className="list-place">
                            {e.place ?? "Lokasi tidak tersedia"}
                            <small>
                              {fmt(e.origin_at, timezone)} · {e.depth_km ?? "—"}{" "}
                              km
                            </small>
                          </span>
                        </button>
                      </li>
                    ))}
                </ol>
              ) : (
                <p className="empty">
                  {locked
                    ? "Belum ada kejadian hingga waktu replay ini."
                    : snapshot?.coverage.status === "complete"
                      ? "Tidak ada kejadian yang memenuhi filter."
                      : "Data belum tersedia untuk rentang ini; coverage belum lengkap."}
                </p>
              )}
              {events.length > 100 && (
                <div className="list-pages">
                  <button
                    disabled={effectiveListPage === 0}
                    onClick={() => setListPage(effectiveListPage - 1)}
                  >
                    Sebelumnya
                  </button>
                  <span>
                    Halaman {effectiveListPage + 1} /{" "}
                    {Math.ceil(events.length / 100)} · 100 per halaman
                  </span>
                  <button
                    disabled={(effectiveListPage + 1) * 100 >= events.length}
                    onClick={() => setListPage(effectiveListPage + 1)}
                  >
                    Berikutnya
                  </button>
                </div>
              )}
            </section>
          </aside>
        </div>
        <footer>
          <span>
            Alat eksplorasi dan pembelajaran · bukan prediksi gempa atau panduan
            keselamatan.
          </span>
          <span>
            Data USGS · Natural Earth ·{" "}
            {config.mode === "demo"
              ? `Capture ${config.snapshot_at ? fmt(config.snapshot_at, timezone) : "—"}`
              : "Katalog yang telah diimpor"}
          </span>
        </footer>
      </main>
    </>
  );
}
export default function App() {
  const config = useQuery({
    queryKey: ["config"],
    queryFn: () => get<Config>("config"),
  });
  if (config.isPending)
    return (
      <main className="startup">
        <h1>SeismoScope</h1>
        <p role="status">Menyiapkan ruang eksplorasi…</p>
      </main>
    );
  if (config.error)
    return (
      <main className="startup">
        <h1>SeismoScope</h1>
        <p role="alert">{config.error.message}</p>
        <p>Pastikan database, migrasi, dan API lokal sudah siap.</p>
        <button onClick={() => config.refetch()}>Coba lagi</button>
      </main>
    );
  return <Workspace config={config.data} />;
}
