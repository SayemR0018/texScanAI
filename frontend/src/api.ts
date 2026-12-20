import { z } from "zod";

const base = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");
const unit = z.number().min(0).max(1);
const model = z.object({
  name: z.string(),
  version: z.string(),
  sha256_short: z.string(),
});
const xy = z.tuple([unit, unit, unit, unit]);
const detection = z.object({
  class_id: z.number().int().nonnegative(),
  class_name: z.string(),
  confidence: unit,
  bbox_xyxy_px: z.array(z.number()).length(4),
  bbox_xyxy_norm: xy,
});
const fabric = z.object({
  request_id: z.string(),
  model,
  image: z.object({ width: z.number(), height: z.number() }),
  inference_ms: z.number(),
  notes: z.array(z.string()),
  conf_floor: unit,
  display_threshold: unit,
  detections: z.array(detection),
});
export type Fabric = z.infer<typeof fabric>;
export type Detection = z.infer<typeof detection>;
export const health = async () => {
  const response = await fetch(base + "/api/health", {
    signal: AbortSignal.timeout(70000),
  });
  if (!response.ok) throw Error("Health check failed");
  return z
    .object({ models: z.record(z.string(), z.object({ loaded: z.boolean() })) })
    .parse(await response.json());
};
export async function detect(file: File) {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(base + "/api/v1/fabric/detect", {
    method: "POST",
    body: form,
    signal: AbortSignal.timeout(75000),
  });
  const json = await response.json();
  if (!response.ok)
    throw Error(json?.error?.message || "Inspection failed. Please retry.");
  return fabric.parse(json);
}
