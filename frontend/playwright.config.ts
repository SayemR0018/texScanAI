import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  expect: { timeout: 80_000 },
  use: {
    baseURL: process.env.TEXSCAN_FRONTEND_URL || "http://127.0.0.1:5173",
    browserName: "chromium",
  },
});
