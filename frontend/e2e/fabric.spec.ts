import { expect, test } from "@playwright/test";
import { readFileSync, readdirSync } from "node:fs";
import { resolve } from "node:path";

test("keyboard stitch inspection uses the live classifier and saves the crop", async ({
  page,
}) => {
  await page.goto("/inspect/stitch");
  const sample = page.getByRole("button", {
    name: "Inspect sample K_00_001.jpg",
  });
  const pending = page.waitForResponse(
    (response) =>
      response.url().endsWith("/api/v1/stitch/classify") &&
      response.request().method() === "POST",
    { timeout: 80000 },
  );
  await sample.focus();
  await page.keyboard.press("Enter");
  const response = await pending;
  expect(response.ok()).toBeTruthy();
  const data = await response.json();
  await expect(page.locator(".results h2")).toHaveText(data.predicted_class);
  await expect(page.locator(".results progress")).toHaveCount(
    data.top_k.length,
  );
  await expect(page.getByText("Saved to browser history.")).toBeVisible();
  await page.screenshot({
    path: "../docs/screenshots/stitch-inspect.png",
    fullPage: true,
  });
  await page.goto("/history");
  await expect(page.locator(".entry")).toContainText(data.predicted_class);
});

test("fabric uploads match the evaluated local ONNX graph", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const cache = resolve("../ml/runs/fabric-E1-seed0/test_predictions");
  const local = new Map(
    readdirSync(cache)
      .filter((p) => p.startsWith("0"))
      .map((p) => {
        const r = JSON.parse(readFileSync(resolve(cache, p), "utf-8"));
        return [r.filename, r.detections];
      }),
  );
  await page.goto("/inspect");
  const input = page.getByLabel("Fabric image", { exact: true });
  for (const file of readdirSync("public/samples").filter((p) =>
    p.startsWith("BDFD9_"),
  )) {
    const pending = page.waitForResponse(
      (r) =>
        r.url().includes("/api/v1/fabric/detect") &&
        r.request().method() === "POST",
      { timeout: 80000 },
    );
    await input.setInputFiles(resolve("public/samples", file));
    const response = await pending;
    expect(response.ok()).toBeTruthy();
    const data = await response.json();
    const expected = local
      .get(file)
      .filter((d: { confidence: number }) => d.confidence >= data.conf_floor);
    expect(data.detections).toHaveLength(expected.length);
    const shown = data.detections.filter(
      (d: { confidence: number }) => d.confidence >= data.display_threshold,
    );
    await expect(page.locator(".results h2")).toHaveText(
      new RegExp(`^${shown.length} detection`),
    );
    await expect(page.locator(".box")).toHaveCount(shown.length);
    await expect(page.locator(".finding")).toHaveCount(shown.length);
    for (const [i, d] of data.detections.entries()) {
      expect(d.class_id).toBe(expected[i].class_id);
      expect(d.confidence).toBeCloseTo(expected[i].confidence, 4);
      for (const [j, v] of d.bbox_xyxy_norm.entries())
        expect(v).toBeCloseTo(expected[i].bbox_xyxy_norm[j], 4);
    }
    for (const [i, d] of shown.entries()) {
      const box = page.locator(".box").nth(i);
      const row = page.locator(".finding").nth(i);
      await expect(row).toContainText(d.class_name);
      await expect(row).toContainText(
        d.bbox_xyxy_px.map(Math.round).join(", "),
      );
      const rendered = await box.evaluate((el) => {
        const b = el.getBoundingClientRect(),
          p = el.parentElement!.getBoundingClientRect();
        return [
          (b.left - p.left) / p.width,
          (b.top - p.top) / p.height,
          (b.right - p.left) / p.width,
          (b.bottom - p.top) / p.height,
        ];
      });
      rendered.forEach((v, j) => expect(v).toBeCloseTo(d.bbox_xyxy_norm[j], 3));
    }
    if (file.includes("0339")) {
      for (const [width, height] of [
        [1440, 900],
        [768, 1024],
        [390, 844],
      ]) {
        await page.setViewportSize({ width, height });
        await page.evaluate(() => document.fonts.ready);
        expect(
          await page.evaluate(() => document.documentElement.scrollWidth),
        ).toBeLessThanOrEqual(width);
        await page.screenshot({
          path: `../docs/screenshots/inspect-${width}x${height}.png`,
          fullPage: true,
        });
      }
      await page.getByRole("slider").press("End");
      await expect(page.locator(".box")).toHaveCount(0);
    }
  }
  await input.setInputFiles({
    name: "invalid.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("not an image"),
  });
  await expect(page.getByRole("alert")).toContainText("JPEG");
  await input.setInputFiles({
    name: "oversized.png",
    mimeType: "image/png",
    buffer: Buffer.alloc(10 * 1024 * 1024 + 1),
  });
  await expect(page.getByRole("alert")).toContainText("limit");
  await page.getByRole("button", { name: "Toggle theme" }).click();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.getByRole("link", { name: "History", exact: true }).click();
  await page.reload();
  await expect(page.locator(".entry")).toHaveCount(6);
  await page.locator(".entry").filter({ hasText: "BDFD9_0339" }).click();
  await expect(page.locator("dialog .box")).toHaveCount(2);
  await page.getByRole("button", { name: "Close" }).click();
  await page.getByRole("link", { name: "Dashboard", exact: true }).click();
  await expect(page.locator(".kpis article").first().locator("h2")).toHaveText(
    "6",
  );
  await expect(page.locator(".model")).not.toHaveCount(0);
  await page.getByRole("link", { name: "Model", exact: true }).click();
  await expect(page.locator(".model").first()).toContainText("DropStitch");
  await page.getByRole("link", { name: "History", exact: true }).click();
  await page.getByRole("button", { name: "Clear all" }).click();
  await page.getByRole("button", { name: "Confirm deletion" }).click();
  await expect(page.getByText("No inspections yet")).toBeVisible();
  expect(errors).toEqual([]);
});
