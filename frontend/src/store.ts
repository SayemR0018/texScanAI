import { openDB, type DBSchema } from "idb";
import type { Result } from "./api";

export type Entry = {
  id: string;
  at: number;
  name: string;
  thumbnail: string;
  result: Result;
};
interface Local extends DBSchema {
  inspections: { key: string; value: Entry };
}
const connect = () =>
  openDB<Local>("texscan", 1, {
    upgrade(db) {
      db.createObjectStore("inspections", { keyPath: "id" });
    },
  });
export async function remember(file: File, result: Result) {
  const image = await createImageBitmap(file);
  const canvas = document.createElement("canvas");
  const ratio = Math.min(1, 320 / Math.max(image.width, image.height));
  canvas.width = Math.max(1, Math.round(image.width * ratio));
  canvas.height = Math.max(1, Math.round(image.height * ratio));
  canvas.getContext("2d")!.drawImage(image, 0, 0, canvas.width, canvas.height);
  image.close();
  const db = await connect();
  try {
    await db.put("inspections", {
      id: result.request_id,
      at: Date.now(),
      name: file.name,
      thumbnail: canvas.toDataURL("image/jpeg", 0.78),
      result,
    });
  } finally {
    db.close();
  }
}
export async function records() {
  const db = await connect();
  try {
    return (await db.getAll("inspections")).sort((a, b) => b.at - a.at);
  } finally {
    db.close();
  }
}
export async function erase(id?: string) {
  const db = await connect();
  try {
    if (id) await db.delete("inspections", id);
    else await db.clear("inspections");
  } finally {
    db.close();
  }
}
export function labels(r: Result) {
  return "detections" in r
    ? r.detections
        .filter((d) => d.confidence >= r.display_threshold)
        .map((d) => d.class_name)
    : [r.predicted_class];
}
export function summarize(entries: Entry[]) {
  const counts = new Map<string, number>();
  const fabric = entries.filter((x) => "detections" in x.result);
  let ms = 0;
  for (const item of entries) {
    ms += item.result.inference_ms;
    for (const label of labels(item.result))
      counts.set(label, (counts.get(label) ?? 0) + 1);
  }
  const classes = Array.from(counts, ([name, count]) => ({ name, count })).sort(
    (a, b) => b.count - a.count,
  );
  return {
    n: entries.length,
    classes,
    mean: entries.length ? ms / entries.length : null,
    share: fabric.length
      ? fabric.filter((x) => labels(x.result).length > 0).length / fabric.length
      : null,
  };
}
