import { test, expect } from "@playwright/test";
test("transect endpoint picking accounts for SVG letterboxing", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1800, height: 1000 });
  await page.goto("/?view=depth");
  await expect(page.locator(".event-list li")).toHaveCount(20);
  await page.getByRole("button", { name: "Pilih A di peta" }).click();
  const svg = page.locator(".map-wrap svg");
  const screen = await svg.evaluate((element) => {
    const p = (element as SVGSVGElement).createSVGPoint();
    p.x = 24 + ((106 - 94) / 48) * 852;
    p.y = 24 + ((7 - -6) / 19) * 337;
    const s = p.matrixTransform((element as SVGSVGElement).getScreenCTM()!);
    return { x: s.x, y: s.y };
  });
  await page.mouse.click(screen.x, screen.y);
  await page.getByRole("button", { name: "Kedalaman", exact: true }).click();
  // MouseEvent client coordinates are quantized to a CSS pixel in Chromium.
  expect(Number(await page.getByLabel("A bujur", { exact: true }).inputValue())).toBeCloseTo(106,1);
  expect(Number(await page.getByLabel("A lintang", { exact: true }).inputValue())).toBeCloseTo(-6,1);
});
