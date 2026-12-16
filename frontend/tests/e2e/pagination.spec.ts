import { test, expect } from "@playwright/test";
test("synthetic pagination clamps when replay shrinks below one page", async ({
  page,
}) => {
  await page.route("**/api/v1/events?**", async (route) => {
    const r = await route.fetch(),
      data = await r.json(),
      start = Date.parse(data.query.start);
    data.events = Array.from({ length: 201 }, (_, i) => ({
      ...data.events[0],
      event_id: `synthetic-page-${i}`,
      place: "SYNTHETIC PAGINATION TEST",
      version_id: i + 1,
      origin_at: new Date(start + i * 1000).toISOString(),
    }));
    data.count = 201;
    data.snapshot_id = "synthetic-pagination-test";
    await route.fulfill({ json: data });
  });
  await page.goto("/");
  await expect(page.locator(".event-list li")).toHaveCount(100);
  await page.getByRole("button", { name: "Berikutnya" }).click();
  await expect(page.locator(".list-pages")).toContainText("Halaman 2");
  const start = await page
    .getByRole("slider", { name: "Waktu replay" })
    .getAttribute("min");
  await page
    .getByRole("slider", { name: "Waktu replay" })
    .fill(String(Number(start) + 99000));
  await expect(page.locator(".event-list li")).toHaveCount(100);
  await expect(page.locator(".list-pages")).toHaveCount(0);
  await page.locator(".event-list li button").first().focus();
  await expect(page.locator(".event-list li button").first()).toBeFocused();
});
