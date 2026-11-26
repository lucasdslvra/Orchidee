import { QueryClient } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { server } from "../test/server";
import AppProviders from "./AppProviders";
import HomePage from "./HomePage";

function renderHomePage() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <AppProviders queryClient={queryClient}>
      <HomePage />
    </AppProviders>,
  );
}

describe("HomePage", () => {
  it("shows that the API is up", async () => {
    renderHomePage();

    expect(await screen.findByText("API OK")).toBeInTheDocument();
  });

  it("shows that the API is unreachable when the health check fails", async () => {
    server.use(http.get("*/api/v1/health/", () => new HttpResponse(null, { status: 503 })));

    renderHomePage();

    expect(await screen.findByText("API injoignable")).toBeInTheDocument();
  });
});
