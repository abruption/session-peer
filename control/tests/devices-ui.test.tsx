// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { Devices } from "../src/web/devices.js";

const device = { principal: "a".repeat(64), name: "Laptop", keyGeneration: 1, revoked: false };
const ok = (value: unknown) => new Response(JSON.stringify(value), { status: 200 });
const fail = () => new Response("{}", { status: 503 });
let container: HTMLDivElement;
let root: Root;

beforeEach(() => {
  (globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  vi.stubGlobal("confirm", vi.fn(() => true));
});
afterEach(async () => {
  await act(async () => root.unmount());
  container.remove();
  vi.unstubAllGlobals();
});
const render = async () => { await act(async () => root.render(<Devices />)); };
const click = async (label: string) => {
  const button = Array.from(container.querySelectorAll("button")).find((b) => b.textContent === label);
  expect(button).toBeDefined();
  await act(async () => button!.click());
};

it("settles a failed initial load and clears the error on retry, including an empty result", async () => {
  const fetchMock = vi.fn().mockResolvedValueOnce(fail()).mockResolvedValueOnce(ok({ devices: [] }));
  vi.stubGlobal("fetch", fetchMock);
  await render();
  expect(container.textContent).toContain("Could not load devices.");
  expect(container.textContent).not.toContain("Loading devices");
  expect(container.textContent).not.toContain("No devices registered yet.");
  await click("Retry");
  expect(container.textContent).toContain("No devices registered yet.");
  expect(container.querySelector('[role="alert"]')).toBeNull();
  expect(fetchMock).toHaveBeenCalledTimes(2);
});

it("retains a confirmed revoke and other rows when refresh fails, then clears the stale warning", async () => {
  const other = { ...device, principal: "b".repeat(64), name: "Phone" };
  const fetchMock = vi.fn().mockResolvedValueOnce(ok({ devices: [device, other] }))
    .mockResolvedValueOnce(ok({ principal: device.principal, revoked: true }))
    .mockResolvedValueOnce(fail())
    .mockResolvedValueOnce(ok({ devices: [{ ...device, revoked: true }, { ...other, keyGeneration: 2 }] }));
  vi.stubGlobal("fetch", fetchMock);
  await render();
  await click("Revoke access");
  const rows = container.querySelectorAll("li");
  expect(rows[0].textContent).toContain("Revoked");
  expect(rows[0].querySelector("button")!.disabled).toBe(true);
  expect(rows[1].textContent).toContain("Phone");
  expect(rows[1].querySelector("button")!.disabled).toBe(false);
  expect(container.textContent).toContain("Device list may be out of date.");
  const posts = fetchMock.mock.calls.filter(([, options]) => options.method === "POST");
  expect(posts).toHaveLength(1);
  expect(posts[0]).toEqual([
    `/api/relay/devices/${device.principal}/revoke`,
    expect.objectContaining({ method: "POST", body: "{}", credentials: "same-origin" }),
  ]);
  await click("Retry");
  expect(container.querySelectorAll("li")[0].textContent).toContain("Revoked");
  expect(container.querySelectorAll("li")[1].textContent).toContain("Key 2");
  expect(container.querySelector('[role="alert"]')).toBeNull();
});

it("ignores an in-flight retry response that finishes after a subsequent revoke", async () => {
  const other = { ...device, principal: "b".repeat(64), name: "Phone" };
  let resolveOld!: (response: Response) => void;
  const old = new Promise<Response>((resolve) => { resolveOld = resolve; });
  const fetchMock = vi.fn().mockResolvedValueOnce(ok({ devices: [other, device] }))
    .mockResolvedValueOnce(ok({ principal: other.principal, revoked: true }))
    .mockResolvedValueOnce(fail())
    .mockReturnValueOnce(old)
    .mockResolvedValueOnce(ok({ principal: device.principal, revoked: true }))
    .mockResolvedValueOnce(fail());
  vi.stubGlobal("fetch", fetchMock);
  await render();
  await click("Revoke access");
  await click("Retry");
  await click("Revoke access");
  await act(async () => { resolveOld(ok({ devices: [{ ...other, revoked: true }, device] })); await old; });
  expect(container.querySelectorAll("li")[1].textContent).toContain("Revoked");
  expect(container.textContent).toContain("Device list may be out of date.");
});

it("keeps a failed revoke separate from list errors and does not post when confirmation is cancelled", async () => {
  const fetchMock = vi.fn().mockResolvedValueOnce(ok({ devices: [device] })).mockResolvedValueOnce(fail());
  vi.stubGlobal("fetch", fetchMock);
  await render();
  vi.stubGlobal("confirm", vi.fn(() => false));
  await click("Revoke access");
  expect(fetchMock).toHaveBeenCalledTimes(1);
  vi.stubGlobal("confirm", vi.fn(() => true));
  await click("Revoke access");
  expect(container.textContent).toContain("Request failed or expired.");
  expect(container.textContent).not.toContain("out of date");
  expect(container.textContent).not.toContain("Retry");
  expect(container.querySelector("li")!.textContent).toContain("Active");
  expect(fetchMock).toHaveBeenCalledTimes(2);
});
