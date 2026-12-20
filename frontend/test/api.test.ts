// @vitest-environment node
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { detect } from "../src/api";
import { labels, summarize } from "../src/store";

test("threshold and dashboard counts reflect a real API response", async () => {
  const bytes = readFileSync("public/samples/BDFD9_0339.webp");
  const file = new File([bytes], "BDFD9_0339.webp", { type: "image/webp" });
  const result = await detect(file);
  if (!("detections" in result))
    throw Error("Detector returned classification");
  expect(labels(result)).toContain("DropStitch");
  expect(labels({ ...result, display_threshold: 1 })).toHaveLength(0);
  const stats = summarize([
    {
      id: result.request_id,
      name: file.name,
      at: Date.now(),
      thumbnail: "",
      result,
    },
  ]);
  expect(stats.share).toEqual(1);
  expect(stats.mean).toEqual(result.inference_ms);
});
