import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import release from "../../docs/results/qualitative_predictions.json" with { type: "json" };
import fabricReport from "../../docs/results/fabric_test_report.json" with { type: "json" };
import stitchReport from "../../docs/results/stitch_test_report.json" with { type: "json" };

const errors = new WeakMap<Page, string[]>();
test.beforeEach(({ page }) => {
  const messages: string[] = [];
  errors.set(page, messages);
  page.on("pageerror", (e) => messages.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") messages.push(m.text());
  });
  page.on("dialog", async (dialog) => {
    messages.push(`unexpected ${dialog.type()}`);
    await dialog.dismiss();
  });
});
test.afterEach(({ page }) => {
  expect(errors.get(page)).toEqual([]);
});

async function capture(page: Page, name: string) {
  await page.evaluate(() => document.fonts.ready);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(page.viewportSize()!.width);
  const folder =
    process.env.TEXSCAN_CAPTURE === "1"
      ? "../docs/screenshots"
      : "../.cache/screens";
  await page.screenshot({
    path: `${folder}/${name}.png`,
    fullPage: true,
    animations: "disabled",
  });
}

test("clean workspace, measured landing and complete model reports", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await expect(page.locator(".numbers")).toContainText(
    `${(100 * fabricReport.map50).toFixed(2)}%`,
  );
  await expect(page.getByText("Both models online")).toBeVisible();
  await capture(page, "landing");
  for (const path of ["/dashboard", "/history"]) {
    await page.goto(path);
    await expect(page.getByText("No inspections yet")).toBeVisible();
    await expect(page.locator(".entry")).toHaveCount(0);
  }
  await page.goto("/model");
  const models = page.locator(".model");
  await expect(models).toHaveCount(2);
  for (const [i, report] of [fabricReport, stitchReport].entries()) {
    const card = models.nth(i);
    const rows = card.locator("table").first().locator("tbody tr");
    await expect(rows).toHaveCount(Object.keys(report.per_class).length);
    for (const [j, [label, metrics]] of Object.entries(
      report.per_class,
    ).entries()) {
      const pct = (x: number) => `${(x * 100).toFixed(2)}%`;
      await expect(rows.nth(j).locator("td")).toHaveText([
        label,
        pct(metrics.precision),
        pct(metrics.recall),
        pct("ap50" in metrics ? metrics.ap50 : metrics["f1-score"]),
        String(metrics.support),
      ]);
    }
  }
  await capture(page, "model-information");
  await page.setViewportSize({ width: 390, height: 844 });
  await page
    .getByText("Training configuration and learning curves")
    .first()
    .click();
  await expect(page.locator(".recharts-surface").first()).toBeVisible();
  await page.getByText("Precision vs recall at IoU 0.50").click();
  await page.getByLabel("PR curve class").selectOption("Hole");
  await expect(page.getByLabel("PR curve class")).toHaveValue("Hole");
  await page.getByText("Confusion matrix", { exact: false }).first().click();
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.goto("/about");
  await expect(page.getByText(/missed every Normal crop/i)).toBeVisible();
  await expect(page.locator("footer")).toContainText("AGPL-3.0");
  await expect(page.locator("footer")).toContainText("CC BY-NC 4.0");
});

test("slow health and sample fetches stay visible and cannot double-submit", async ({
  page,
}) => {
  let ready!: () => void;
  const gate = new Promise<void>((resolve) => {
    ready = resolve;
  });
  await page.route("**/api/health", async (route) => {
    await gate;
    await route.continue();
  });
  await page.goto("/inspect");
  await expect(page.getByText(/Waiting for the server/)).toBeVisible();
  ready();
  await expect(page.getByText("Both models online")).toBeVisible();
  let releaseSample!: () => void;
  const sampleGate = new Promise<void>((resolve) => {
    releaseSample = resolve;
  });
  await page.route("**/samples/BDFD9_1047.jpg", async (route) => {
    await sampleGate;
    await route.continue();
  });
  let submissions = 0;
  page.on("request", (req) => {
    if (req.method() === "POST") submissions++;
  });
  await page
    .getByRole("button", { name: "Inspect sample BDFD9_1047.jpg" })
    .click();
  await expect(
    page.getByRole("button", { name: "Inspect sample BDFD9_0339.webp" }),
  ).toBeDisabled();
  await expect(page.getByText(/Inspecting image/)).toBeVisible();
  releaseSample();
  await expect(page.locator(".reference")).toContainText("Setup");
  await expect(page.locator(".results h2")).toContainText("0 detections");
  await expect(page.getByText(/No detection does not rule out/)).toBeVisible();
  expect(submissions).toBe(1);
  await page.goto("/dashboard");
  await expect(page.getByText("No displayed predictions.")).toBeVisible();
});

test("keyboard stitch inspection uses the live classifier and saves the crop", async ({
  page,
}) => {
  await page.goto("/inspect/stitch");
  await expect(page.locator(".samples button")).toHaveCount(
    release.stitch.length,
  );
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
  const evidence = release.stitch.find((s) => s.file === "K_00_001.jpg")!;
  expect(data.predicted_class).toBe(evidence.predicted);
  expect(data.model.sha256_short).toBe(release.stitch_sha256.slice(0, 12));
  await expect(page.locator(".reference")).toContainText(evidence.class);
  await expect(page.locator(".results h2")).toHaveText(data.predicted_class);
  await expect(page.locator(".results progress")).toHaveCount(
    data.top_k.length,
  );
  await expect(page.getByText("Saved to browser history.")).toBeVisible();
  await capture(page, "stitch-inspect");
  for (const [width, height] of [
    [390, 844],
    [768, 1024],
    [1920, 1080],
  ]) {
    await page.setViewportSize({ width, height });
    expect(
      await page.evaluate(() => document.documentElement.scrollWidth),
    ).toBeLessThanOrEqual(width);
  }
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download JSON" }).click();
  expect(
    JSON.parse(readFileSync(await (await download).path(), "utf8")),
  ).toEqual(data);
  await page.goto("/history");
  await expect(page.locator(".entry")).toContainText(data.predicted_class);
  await page.reload();
  await expect(page.locator(".entry")).toHaveCount(1);
  await page.goto("/dashboard");
  await expect(page.locator(".kpis article").first().locator("h2")).toHaveText(
    "1",
  );
  await expect(page.locator(".kpis")).toContainText("N/A");
});

test("fabric uploads match the evaluated local ONNX graph", async ({
  page,
}) => {
  await page.goto("/inspect");
  const input = page.getByLabel("Fabric image", { exact: true });
  await expect(page.locator(".samples button")).toHaveCount(
    release.fabric.length,
  );
  for (const { file, predictions } of release.fabric) {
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
    const expected = predictions.filter((d) => d.confidence >= data.conf_floor);
    expect(data.model.sha256_short).toBe(release.fabric_sha256.slice(0, 12));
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
      expect(d.class_name).toBe(expected[i].class);
      expect(d.confidence).toBeCloseTo(expected[i].confidence, 4);
      for (const [j, v] of d.bbox_xyxy_norm.entries())
        expect(v).toBeCloseTo(expected[i].box_xyxy_norm[j], 4);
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
      await expect(page.getByText("Saved to browser history.")).toBeVisible();
      for (const [width, height] of [
        [1920, 1080],
        [1440, 900],
        [768, 1024],
        [390, 844],
      ]) {
        await page.setViewportSize({ width, height });
        await capture(page, `inspect-${width}x${height}`);
      }
      const toggle = page.getByRole("button", { name: "Hole", exact: true });
      await toggle.focus();
      await page.keyboard.press("Space");
      await expect(toggle).toHaveAttribute("aria-pressed", "false");
      await expect(page.locator(".box")).toHaveCount(shown.length - 1);
      const png = page.waitForEvent("download");
      await page
        .getByRole("button", { name: "Download annotated PNG" })
        .click();
      const bytes = readFileSync(await (await png).path());
      expect(bytes.toString("ascii", 1, 4)).toBe("PNG");
      expect([bytes.readUInt32BE(16), bytes.readUInt32BE(20)]).toEqual([
        data.image.width,
        data.image.height,
      ]);
      const json = page.waitForEvent("download");
      await page.getByRole("button", { name: "Download JSON" }).click();
      expect(
        JSON.parse(readFileSync(await (await json).path(), "utf8")),
      ).toEqual(data);
      await toggle.click();
      await page.getByRole("slider").press("End");
      await expect(page.locator(".box")).toHaveCount(0);
      await page.getByRole("slider").press("Home");
      await expect(page.locator(".box")).toHaveCount(expected.length);
      await page.setViewportSize({ width: 1440, height: 900 });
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
  await expect(page.locator(".entry")).toHaveCount(release.fabric.length);
  await capture(page, "history");
  await page.locator(".entry").filter({ hasText: "BDFD9_0339" }).click();
  await expect(page.locator("dialog .box")).toHaveCount(2);
  await page.getByRole("button", { name: "Close" }).click();
  await page.getByRole("link", { name: "Dashboard", exact: true }).click();
  await expect(page.locator(".kpis article").first().locator("h2")).toHaveText(
    String(release.fabric.length),
  );
  await page.reload();
  await expect(page.locator(".kpis article").first().locator("h2")).toHaveText(
    String(release.fabric.length),
  );
  await expect(page.locator(".model")).not.toHaveCount(0);
  await capture(page, "dashboard");
  await page.getByRole("link", { name: "Model", exact: true }).click();
  await expect(page.locator(".model").first()).toContainText("DropStitch");
  await page.getByRole("link", { name: "History", exact: true }).click();
  await page.getByRole("button", { name: "Clear all" }).click();
  await page.getByRole("button", { name: "Confirm deletion" }).click();
  await expect(page.getByText("No inspections yet")).toBeVisible();
});
