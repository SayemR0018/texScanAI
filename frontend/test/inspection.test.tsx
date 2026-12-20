import "fake-indexeddb/auto";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { expect, test } from "vitest";
import Records from "../src/records";
import { erase, records, summarize } from "../src/store";

test("a clean browser has no recorded inspections", async () => {
  await erase();
  render(
    <MemoryRouter>
      <QueryClientProvider client={new QueryClient()}>
        <Records dashboard />
      </QueryClientProvider>
    </MemoryRouter>,
  );
  expect(await screen.findByText("No inspections yet")).toBeTruthy();
  expect(await records()).toHaveLength(0);
  expect(summarize([]).mean).toBeNull();
});
