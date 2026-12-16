import { describe, it, expect } from "vitest";
import {
  globe,
  inverse,
  angular,
  R,
  transect,
  validateTransect,
  depthColor,
  resample,
} from "../src/geometry/earth";
describe("Spherical coordinate contract", () => {
  it("has three independently known axis landmarks", () => {
    expect(globe([0, 0])).toEqual([1, 0, -0]);
    expect(globe([90, 0])[2]).toBeCloseTo(-1);
    expect(globe([0, 90])[1]).toBeCloseTo(1);
  });
  it.each([
    [110, -7],
    [-170, 40],
    [179, -50],
    [-90, -10],
  ])("round trips %s,%s", (lon, lat) => {
    const p = inverse(globe([lon, lat]));
    expect(p[0]).toBeCloseTo(lon);
    expect(p[1]).toBeCloseTo(lat);
  });
  it("measures quarter equator and transect signs", () => {
    expect(R * angular([0, 0], [90, 0])).toBeCloseTo(10007.543398, 4);
    const a = transect([0, 0], [10, 0], [0, 0]);
    expect(a.along).toBe(0);
    expect(a.cross).toBeCloseTo(0);
    const north = transect([0, 0], [10, 0], [5, 1]);
    expect(north.cross).toBeCloseTo(-111.194927, 4);
    expect(north.along).toBeCloseTo(555.974633, 4);
    const reverse = transect([10, 0], [0, 0], [5, 1]);
    expect(reverse.cross).toBeCloseTo(111.194927, 4);
    expect(transect([0, 0], [10, 0], [5, 0]).cross).toBeCloseTo(0);
  });
  it("rejects invalid endpoints and width", () => {
    expect(validateTransect([105, -6], [115, -10], 150)).toBe(true);
    expect(validateTransect([105, -6], [105, -6], 150)).toBe(false);
    expect(validateTransect([90, -6], [115, -10], 150)).toBe(false);
    expect(validateTransect([105, -6], [115, -10], 501)).toBe(false);
  });
  it("encodes exact bins and unknown honestly", () => {
    expect([-1, 0, 69.999, 70, 299.999, 300, null].map(depthColor)).toEqual([
      "#EB8FA1",
      "#F2C14E",
      "#F2C14E",
      "#2EC4B6",
      "#2EC4B6",
      "#9D8DF1",
      "#A5AFBA",
    ]);
  });
  it("resamples on the great circle", () => {
    const points = resample([
      [0, 0],
      [10, 0],
    ]);
    expect(points.length).toBeGreaterThan(5);
    expect(points.at(-1)).toEqual([10, 0]);
    points.forEach((p) => expect(p[1]).toBeCloseTo(0));
  });
});
