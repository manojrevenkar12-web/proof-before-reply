import { fireEvent, render, screen } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";

const data = JSON.parse(readFileSync(resolve(__dirname, "../public/data/results.json"), "utf8"));

afterEach(() => vi.unstubAllGlobals());

const serve = (status: number, body: unknown) =>
  vi.stubGlobal("fetch", vi.fn(async () => ({ ok: status < 400, status, json: async () => body })));

describe("dashboard", () => {
  it("replays the hero ticket, compares every design and switches the measure", async () => {
    serve(200, data);
    render(<App />);
    expect(await screen.findByRole("list", { name: /What the platform did/ })).toBeTruthy();
    expect(screen.getAllByText(/Replay stopped: UI-40/).length).toBeGreaterThan(0);
    expect(screen.getAllByRole("button", { pressed: false }).length).toBe(data.designs.length - 1);
    fireEvent.click(screen.getByRole("radio", { name: "Cost per ticket" }));
    expect(screen.getByRole("list", { name: /Cost per ticket by design/ })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: /Support team only/ }));
    expect(await screen.findByText(/every ticket answered by a support agent/)).toBeTruthy();
  });

  it("shows platform and bot side by side for each kind of ticket", async () => {
    serve(200, data);
    render(<App />);
    fireEvent.click(await screen.findByRole("radio", { name: "A real defect" }));
    expect(await screen.findByText(/LW-900 in Lohnwerk 2027.1/)).toBeTruthy();
    expect(screen.getAllByText(/^(Right outcome|Wrong reply sent)$/).length).toBe(2);
  });

  it("says what to run when there are no results, and offers a retry on errors", async () => {
    serve(404, {});
    const { unmount } = render(<App />);
    expect(await screen.findByText("No results yet")).toBeTruthy();
    unmount();
    serve(500, {});
    render(<App />);
    expect(await screen.findByRole("alert")).toBeTruthy();
  });
});
