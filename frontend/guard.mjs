import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

const forbidden = /mock|fake|dummy|["']?detections["']?\s*(?::|=)\s*\[\s*\{/i;
for (const file of readdirSync("src", { recursive: true })) {
  if (!/\.[jt]sx?$/.test(file) || /(?:^|[\\/])__fixtures__[\\/]/.test(file))
    continue;
  if (forbidden.test(readFileSync(join("src", file), "utf8")))
    throw Error(`Disallowed prediction source in ${file}`);
}
