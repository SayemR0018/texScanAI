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
const stitch = fabric
  .pick({
    request_id: true,
    model: true,
    image: true,
    inference_ms: true,
    notes: true,
  })
  .extend({
    top_k: z
      .array(z.object({ class_name: z.string(), probability: unit }))
      .min(1),
    predicted_class: z.string(),
    is_uncertain: z.boolean(),
    binary: z.object({ defect_probability: unit }),
  });
export type Stitch = z.infer<typeof stitch>;
export type Result = Fabric | Stitch;
export const models = async () => {
  const response = await fetch(base + "/api/models", {
    signal: AbortSignal.timeout(70000),
  });
  if (!response.ok) throw Error("Cannot load evaluation reports.");
  return z
    .record(
      z.string(),
      z.object({
        name: z.string(),
        version: z.string(),
        training_commit: z.string(),
        input_size: z.number(),
        pretrained: z.string(),
        classes: z.array(z.string()),
        threshold: unit,
        settings: z.record(z.string(), z.unknown()).optional(),
        training: z.record(z.string(), z.unknown()),
        dataset: z.object({
          name: z.string(),
          license: z.string(),
          doi: z.string(),
          split: z.record(z.string(), z.number()),
        }),
        history: z.array(
          z.record(z.string(), z.union([z.number(), z.string()])),
        ),
        evaluation: z.object({
          images: z.number(),
          parameters: z.number(),
          ci: z.object({
            macro: z
              .object({ ap50: z.array(unit), ap50_95: z.array(unit) })
              .optional(),
            accuracy: z.array(unit).optional(),
            macro_f1: z.array(unit).optional(),
          }),
          recall_grid: z.array(unit).optional(),
          utc: z.string(),
          map50: unit.optional(),
          map50_95: unit.optional(),
          accuracy: unit.optional(),
          macro_f1: unit.optional(),
          latency: z.object({ median_ms: z.number(), p95_ms: z.number() }),
          per_class: z.record(
            z.string(),
            z.object({
              ap50: unit.optional(),
              pr50: z.array(unit).optional(),
              ap50_95: unit.optional(),
              precision: unit,
              recall: unit,
              "f1-score": unit.optional(),
              support: z.number(),
            }),
          ),
          confusion: z.object({
            normalized: z.array(z.array(unit)),
            labels: z.array(z.string()),
          }),
        }),
      }),
    )
    .parse(await response.json());
};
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
export async function detect(
  file: File,
  seam = false,
  signal?: AbortSignal,
): Promise<Result> {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(
    base + (seam ? "/api/v1/stitch/classify" : "/api/v1/fabric/detect"),
    {
      method: "POST",
      body: form,
      signal: AbortSignal.any([
        AbortSignal.timeout(75000),
        ...(signal ? [signal] : []),
      ]),
    },
  );
  const json = await response.json().catch(() => null);
  if (!response.ok)
    throw Error(
      json?.error?.message ||
        `Inspection failed (${response.status}). Please retry.`,
    );
  const result = (seam ? stitch : fabric).safeParse(json);
  if (!result.success)
    throw Error("The server returned an invalid inspection. Please retry.");
  return result.data;
}
