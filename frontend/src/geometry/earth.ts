export type Point = [number, number];
export const R = 6371;
const rad = Math.PI / 180;
const clamp = (n: number) => Math.max(-1, Math.min(1, n));
export function globe([lon, lat]: Point, r = 1): [number, number, number] {
  return [
    r * Math.cos(lat * rad) * Math.cos(lon * rad),
    r * Math.sin(lat * rad),
    -r * Math.cos(lat * rad) * Math.sin(lon * rad),
  ];
}
export function inverse([x, y, z]: [number, number, number]): Point {
  const r = Math.hypot(x, y, z);
  if (!r) throw Error("Zero vector");
  return [Math.atan2(-z, x) / rad, Math.asin(clamp(y / r)) / rad];
}
export function angular(a: Point, b: Point) {
  const p = a[1] * rad,
    q = b[1] * rad;
  return (
    2 *
    Math.asin(
      Math.sqrt(
        Math.max(
          0,
          Math.min(
            1,
            Math.sin((q - p) / 2) ** 2 +
              Math.cos(p) *
                Math.cos(q) *
                Math.sin(((b[0] - a[0]) * rad) / 2) ** 2,
          ),
        ),
      ),
    )
  );
}
export function bearing(a: Point, b: Point) {
  const p = a[1] * rad,
    q = b[1] * rad,
    d = (b[0] - a[0]) * rad;
  return Math.atan2(
    Math.sin(d) * Math.cos(q),
    Math.cos(p) * Math.sin(q) - Math.sin(p) * Math.cos(q) * Math.cos(d),
  );
}
export function transect(a: Point, b: Point, p: Point) {
  const delta = angular(a, p),
    theta = bearing(a, p) - bearing(a, b);
  return {
    along: R * Math.atan2(Math.sin(delta) * Math.cos(theta), Math.cos(delta)),
    cross: R * Math.asin(clamp(Math.sin(delta) * Math.sin(theta))),
    length: R * angular(a, b),
  };
}
export function validateTransect(a: Point, b: Point, width: number) {
  const inside = ([lon, lat]: Point) =>
    Number.isFinite(lon) &&
    Number.isFinite(lat) &&
    lon >= 94 &&
    lon <= 142 &&
    lat >= -12 &&
    lat <= 7;
  const km = R * angular(a, b);
  return (
    inside(a) &&
    inside(b) &&
    km >= 50 &&
    km <= 3000 &&
    width >= 25 &&
    width <= 500
  );
}
export function depthColor(d: number | null) {
  return d === null
    ? "#A5AFBA"
    : d < 0
      ? "#EB8FA1"
      : d < 70
        ? "#F2C14E"
        : d < 300
          ? "#2EC4B6"
          : "#9D8DF1";
}
export function markerRadius(m: number | null) {
  return 0.003 + 0.0008 * Math.max(0, Math.min(9, m ?? 0));
}
export function resample(line: Point[]): Point[] {
  const result: Point[] = [];
  for (let i = 0; i < line.length - 1; i++) {
    const a = globe(line[i]),
      b = globe(line[i + 1]),
      d = angular(line[i], line[i + 1]),
      steps = Math.max(1, Math.ceil(d / (2 * rad)));
    for (let j = 0; j < steps; j++) {
      const t = j / steps;
      if (d < 1e-8) {
        result.push(line[i]);
        continue;
      }
      const f = Math.sin((1 - t) * d) / Math.sin(d),
        g = Math.sin(t * d) / Math.sin(d);
      result.push(
        inverse([
          a[0] * f + b[0] * g,
          a[1] * f + b[1] * g,
          a[2] * f + b[2] * g,
        ]),
      );
    }
  }
  if (line.length) result.push(line.at(-1)!);
  return result;
}
