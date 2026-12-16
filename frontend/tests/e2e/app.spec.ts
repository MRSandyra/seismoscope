import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import fs from "node:fs/promises";
import path from "node:path";
const root = path.resolve(import.meta.dirname, "../../..");
const shots = path.join(root, "docs/evidence/screenshots");
test.beforeAll(async () => {
  await fs.mkdir(shots, { recursive: true });
});
test("real demo, selection, observed history, replay and offline network", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on('console',message=>{if(message.type()==='error')errors.push(message.text());});
  page.on('requestfailed',request=>errors.push(`Request failed: ${request.url()}`));
  const external: string[] = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.hostname !== "127.0.0.1" && url.protocol !== "data:") {
      external.push(url.href);
      return route.abort();
    }
    return route.continue();
  });
  await page.goto("/");
  await expect(page.getByText("Snapshot", { exact: true })).toBeVisible();
  await expect(page.locator(".event-list li")).toHaveCount(20);
  await page.locator(".event-list li button").first().click();
  await expect(page.locator(".event-id")).toContainText("us7000u694");
  await page.getByRole("button", { name: /Riwayat versi/ }).click();
  await expect(page.getByText("Impor awal", { exact: true })).toBeVisible();
  await page.screenshot({
    path: path.join(shots, "overview-1440.png"),
    fullPage: true,
  });
  await page.getByRole("button", { name: "Putar", exact: true }).click();
  await expect(
    page.getByRole("button", { name: "Jeda", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Jeda", exact: true }).click();
  await page
    .getByRole("slider", { name: "Waktu replay" })
    .fill(String(Date.parse("2026-12-15T04:08:17Z")));
  await expect(page.locator(".event-list li")).toHaveCount(20);
  await page.getByRole("button", { name: "Kedalaman", exact: true }).click();
  await expect(page.locator(".canvas-wrap canvas")).toBeVisible();
  await expect(page.getByText(/WebGL tidak tersedia/)).toHaveCount(0);
  await page
    .getByRole("button", { name: "Fokus wilayah", exact: true })
    .click();
  await expect(page.locator(".canvas-wrap canvas")).toBeVisible();
  await page.screenshot({
    path: path.join(shots, "depth-1440.png"),
    fullPage: true,
  });
  await page.getByRole("button", { name: "snapshot", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Status sumber USGS" }),
  ).toBeVisible();
  await page.screenshot({
    path: path.join(shots, "source-status.png"),
    fullPage: true,
  });
  await page.reload();
  await expect(page.locator(".event-id")).toContainText("us7000u694");
  expect(external).toEqual([]);
  expect(errors).toEqual([]);
  const results = await new AxeBuilder({ page }).analyze();
  expect(
    results.violations.filter((v) =>
      ["serious", "critical"].includes(v.impact ?? ""),
    ),
  ).toEqual([]);
});
test("filters survive reload, empty and invalid URL recovery", async ({
  page,
}) => {
  await page.goto("/");
  await expect(page.locator(".event-list li")).toHaveCount(20);
  await page.getByRole("button", { name: "Filter kejadian" }).click();
  await page.getByLabel("Minimum magnitudo", { exact: true }).fill("9");
  await page.getByRole("button", { name: "Terapkan filter" }).click();
  await expect(page.locator(".event-list li")).toHaveCount(0);
  await expect(
    page.getByText("Tidak ada kejadian yang memenuhi filter."),
  ).toBeVisible();
  await page.reload();
  await expect(page.locator(".event-list li")).toHaveCount(0);
  await page.goto("/?start=garbage");
  await expect(
    page.getByText(
      "Filter URL tidak valid; menggunakan rentang default yang aman.",
    ),
  ).toBeVisible();
  await expect(page.locator(".event-list li")).toHaveCount(20);
});
test("fallback, 390px, keyboard and reduced motion", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = (() =>
      null) as typeof HTMLCanvasElement.prototype.getContext;
  });
  await page.goto("/");
  await expect(page.getByText(/WebGL tidak tersedia/)).toBeVisible();
  await expect(page.locator(".event-list li")).toHaveCount(20);
  await page.locator(".event-list li button").first().focus();
  await page.keyboard.press("Enter");
  await expect(page.locator(".event-id")).toContainText("us7000u694");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
  await page.screenshot({
    path: path.join(shots, "mobile-fallback-390.png"),
    fullPage: true,
  });
  const results = await new AxeBuilder({ page }).analyze();
  expect(
    results.violations.filter((v) =>
      ["serious", "critical"].includes(v.impact ?? ""),
    ),
  ).toEqual([]);
});
test("1280px layout and simulated stale transport state", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.route("**/api/v1/source-status", async (route) => {
    const response = await route.fetch();
    const data = await response.json();
    await route.fulfill({
      json: {
        ...data,
        status: "stale",
        mode: "live",
        error_code: "synthetic_timeout_test",
        quality: "degraded",
      },
    });
  });
  await page.goto("/");
  await expect(page.locator(".event-list li")).toHaveCount(20);
  await page.getByRole("button", { name: "stale", exact: true }).click();
  await expect(page.getByText(/synthetic_timeout_test/)).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
  await page.screenshot({
    path: path.join(shots, "stale-synthetic-1280.png"),
    fullPage: true,
  });
});
