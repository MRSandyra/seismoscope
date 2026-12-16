import { test, expect } from "@playwright/test";
import { PerspectiveCamera, Vector3 } from "three";
import { globe } from "../../src/geometry/earth";
test("globe picking and SVG depth selection use the same event identity", async ({
  page,
}) => {
  await page.addInitScript(() => {
    const state = window as unknown as { __draws: number };
    state.__draws = 0;
    const draw = WebGL2RenderingContext.prototype.drawElementsInstanced;
    WebGL2RenderingContext.prototype.drawElementsInstanced = function (
      ...args
    ) {
      state.__draws++;
      return draw.apply(this, args);
    };
  });
  await page.goto("/");
  await expect(page.locator(".event-list li")).toHaveCount(20);
  await page.waitForFunction(
    () => (window as unknown as { __draws: number }).__draws > 0,
  );
  const canvas = page.locator("canvas"),
    box = await canvas.boundingBox();
  expect(box).not.toBeNull();
  const camera = new PerspectiveCamera(
    44,
    box!.width / box!.height,
    0.001,
    100,
  );
  camera.position.set(...globe([118, -4], 2.65));
  camera.lookAt(0, 0, 0);
  camera.updateMatrixWorld();
  const point = new Vector3(...globe([125.3333, 5.4061], 1.005)).project(
    camera,
  );
  await canvas.click({
    position: {
      x: ((point.x + 1) / 2) * box!.width,
      y: ((1 - point.y) / 2) * box!.height,
    },
  });
  await expect(page.locator(".event-id")).toContainText("us7000u694");
  let requests = 0;
  page.on("request", (r) => {
    if (r.url().includes("/api/v1/events?")) requests++;
  });
  await page.getByRole("button", { name: "Putar", exact: true }).click();
  await page.getByRole("button", { name: "Jeda", exact: true }).click();
  await page
    .getByRole("slider", { name: "Waktu replay" })
    .fill(String(Date.parse("2026-12-15T04:08:17Z")));
  expect(requests).toBe(0);
  await page.getByRole("button", { name: "Kedalaman", exact: true }).click();
  await page
    .locator(".section-chart circle")
    .filter({ has: page.locator("title", { hasText: "us6000uhb3" }) })
    .click();
  await expect(page.locator(".event-id")).toContainText("us6000uhb3");
  await expect(
    page.locator(".event-list button[aria-pressed=true]"),
  ).toContainText("64.449");
});
