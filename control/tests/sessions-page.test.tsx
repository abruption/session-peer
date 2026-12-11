// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { Sessions } from "../src/web/sessions.js";

const current = { id: "current", current: true, userAgent: "Browser", createdAt: "2026-10-03T00:00:00Z", expiresAt: "2026-10-04T00:00:00Z" };
const first = { ...current, id: "cli-one", current: false, userAgent: "First CLI" };
const second = { ...first, id: "cli-two", userAgent: "Second CLI" };
const ok = (value: unknown) => new Response(JSON.stringify(value), { status: 200 });
const revoked = () => ok({ ok: true });
const fail = () => new Response("{}", { status: 503 });
const revokeRequest = expect.objectContaining({
  method: "POST", body: "{}", credentials: "same-origin",
});
let container: HTMLDivElement;
let root: Root;
let navigate: ReturnType<typeof vi.fn<(path: string) => void>>;
beforeEach(() => {
  (globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT: boolean }).IS_REACT_ACT_ENVIRONMENT = true;
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  navigate = vi.fn<(path: string) => void>();
  vi.stubGlobal("confirm", vi.fn(() => true));
});
afterEach(async () => { await act(async () => root.unmount()); container.remove(); vi.unstubAllGlobals(); });
const render = async () => { await act(async () => root.render(<Sessions navigate={navigate} />)); };
const findButton = (label: string) => {
  const button = Array.from(container.querySelectorAll("button")).find((b) => b.textContent === label);
  expect(button).toBeDefined();
  return button!;
};
const click = async (label: string) => { await act(async () => findButton(label).click()); };

it("settles initial failure and clears the list error after retry", async () => {
  vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(fail()).mockResolvedValueOnce(ok({ sessions: [] })));
  await render();
  expect(container.textContent).toContain("Could not load sessions.");
  expect(container.textContent).not.toContain("Loading sessions");
  expect(container.querySelector("ul")).toBeNull();
  await click("Retry");
  expect(container.querySelector('[role="alert"]')).toBeNull();
  expect(container.querySelector("ul")).not.toBeNull();
});

it("removes only the confirmed session on failed refresh and recovers on retry", async () => {
  const fetchMock = vi.fn().mockResolvedValueOnce(ok({ sessions: [current, first, second] }))
    .mockResolvedValueOnce(revoked()).mockResolvedValueOnce(fail()).mockResolvedValueOnce(ok({ sessions: [current, second] }));
  vi.stubGlobal("fetch", fetchMock);
  await render();
  await click("Revoke");
  expect(container.textContent).not.toContain("First CLI");
  expect(container.textContent).toContain("Second CLI");
  expect(container.textContent).toContain("This browser");
  expect(container.textContent).toContain("Session list may be out of date.");
  expect(fetchMock).toHaveBeenNthCalledWith(2, "/api/control/sessions/cli-one/revoke", revokeRequest);
  await click("Retry");
  expect(container.querySelector('[role="alert"]')).toBeNull();
  expect(container.querySelectorAll("li")).toHaveLength(2);
});

it("keeps only this browser after revoking others when refresh fails", async () => {
  const fetchMock = vi.fn().mockResolvedValueOnce(ok({ sessions: [current, first, second] }))
    .mockResolvedValueOnce(revoked()).mockResolvedValueOnce(fail());
  vi.stubGlobal("fetch", fetchMock);
  await render();
  await click("Revoke other sessions");
  expect(container.querySelectorAll("li")).toHaveLength(1);
  expect(container.textContent).toContain("This browser");
  expect(container.textContent).toContain("Session list may be out of date.");
  expect(fetchMock).toHaveBeenNthCalledWith(2, "/api/control/sessions/revoke-others", revokeRequest);
});

it("ignores a delayed retry that completes after a confirmed revoke", async () => {
  let resolveOld!: (response: Response) => void;
  const old = new Promise<Response>((resolve) => { resolveOld = resolve; });
  vi.stubGlobal("fetch", vi.fn().mockResolvedValueOnce(ok({ sessions: [current, first, second] }))
    .mockResolvedValueOnce(revoked()).mockResolvedValueOnce(fail())
    .mockReturnValueOnce(old).mockResolvedValueOnce(revoked()).mockResolvedValueOnce(fail()));
  await render();
  await click("Revoke");
  await click("Retry");
  await click("Revoke");
  await act(async () => { resolveOld(ok({ sessions: [current, second] })); await old; });
  expect(container.querySelectorAll("li")).toHaveLength(1);
  expect(container.textContent).not.toContain("Second CLI");
  expect(container.textContent).toContain("Session list may be out of date.");
});

it("preserves rows on action failure, respects cancellation, and redirects after revoke all without a GET", async () => {
  const fetchMock = vi.fn().mockResolvedValueOnce(ok({ sessions: [current, first] }))
    .mockResolvedValueOnce(fail()).mockResolvedValueOnce(revoked());
  vi.stubGlobal("fetch", fetchMock);
  await render();
  vi.stubGlobal("confirm", vi.fn(() => false));
  await click("Revoke all sessions");
  expect(fetchMock).toHaveBeenCalledTimes(1);
  vi.stubGlobal("confirm", vi.fn(() => true));
  await click("Revoke all sessions");
  expect(container.textContent).toContain("Request failed or expired.");
  expect(container.textContent).toContain("First CLI");
  expect(container.textContent).not.toContain("out of date");
  await click("Revoke all sessions");
  expect(navigate).toHaveBeenCalledWith("/login");
  expect(fetchMock).toHaveBeenCalledTimes(3);
  expect(fetchMock).toHaveBeenNthCalledWith(3, "/api/control/sessions/revoke-all", revokeRequest);
  expect(findButton("Revoke all sessions").disabled).toBe(true);
});

it("prevents duplicate actions while a revoke is pending", async () => {
  let resolvePost!: (response: Response) => void;
  const post = new Promise<Response>((resolve) => { resolvePost = resolve; });
  const fetchMock = vi.fn().mockResolvedValueOnce(ok({ sessions: [current, first] }))
    .mockReturnValueOnce(post).mockResolvedValueOnce(ok({ sessions: [current] }));
  vi.stubGlobal("fetch", fetchMock);
  await render();
  const firstRevoke = findButton("Revoke");
  const revokeOthers = findButton("Revoke other sessions");
  await act(async () => {
    firstRevoke.click();
    expect(revokeOthers.disabled).toBe(false);
    revokeOthers.click();
  });
  expect(fetchMock).toHaveBeenCalledTimes(2);
  expect(revokeOthers.disabled).toBe(true);
  await act(async () => { resolvePost(revoked()); await post; });
  expect(fetchMock).toHaveBeenCalledTimes(3);
  expect(container.querySelectorAll("li")).toHaveLength(1);
});
