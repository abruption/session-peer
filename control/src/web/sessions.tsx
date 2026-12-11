import { useEffect, useRef, useState } from "react";
import { api } from "./api.js";
import { SessionList, type AccountSession } from "./session-list.js";

export function Sessions({ navigate = (path: string) => location.assign(path) }: {
  navigate?: (path: string) => void;
}) {
  const [sessions, setSessions] = useState<AccountSession[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [listError, setListError] = useState("");
  const [actionError, setActionError] = useState("");
  const [busy, setBusy] = useState(false);
  const actionInFlight = useRef(false);
  const requestId = useRef(0);

  async function refresh() {
    const id = ++requestId.current;
    setLoading(true);
    try {
      const result = await api<{ sessions: AccountSession[] }>("/api/control/sessions");
      if (id !== requestId.current) return;
      setSessions(result.sessions);
      setListError("");
    } catch (e) {
      if (id !== requestId.current) return;
      setListError((e as Error).message);
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }

  useEffect(() => {
    void refresh();
    return () => { requestId.current++; };
  }, []);

  async function revoke(target: { kind: "one"; id: string } | { kind: "others" | "all" }) {
    if (actionInFlight.current) return;
    const confirmation = target.kind === "all"
      ? "Sign out every browser and CLI login, including this browser?"
      : target.kind === "others"
        ? "Revoke every other browser and CLI login? This browser will stay signed in."
        : "Revoke this login access? CLI users will need to log in again.";
    if (!window.confirm(confirmation)) return;
    actionInFlight.current = true;
    setBusy(true);
    setActionError("");
    const path = target.kind === "one"
      ? `/api/control/sessions/${encodeURIComponent(target.id)}/revoke`
      : target.kind === "others"
        ? "/api/control/sessions/revoke-others"
        : "/api/control/sessions/revoke-all";
    let redirecting = false;
    try {
      await api(path, {});
      // A GET started before the confirmed mutation cannot replace its result.
      requestId.current++;
      if (target.kind === "all") {
        navigate("/login");
        redirecting = true;
        return;
      }
      setSessions((current) => current?.filter((session) =>
        target.kind === "one" ? session.id !== target.id : session.current
      ) ?? null);
      await refresh();
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      if (!redirecting) {
        actionInFlight.current = false;
        setBusy(false);
      }
    }
  }

  return (
    <>
      <h1>Active sessions</h1>
      <p className="muted">Browser and CLI logins expire 24 hours after sign-in. Activity does not extend them.</p>
      <p className="warning">Device revocation does not revoke account login access. If a login.json was copied or a device was lost, revoke its session here as well. If unsure, revoke all other sessions.</p>
      {actionError && <p role="alert" className="error">{actionError}</p>}
      {listError && (
        <div role="alert" className="error">
          <p>{sessions === null ? "Could not load sessions." : "Session list may be out of date."} {listError}</p>
          <button disabled={loading || busy} onClick={() => void refresh()}>Retry</button>
        </div>
      )}
      <div className="actions">
        <button disabled={busy || !sessions} onClick={() => void revoke({ kind: "others" })}>Revoke other sessions</button>
        <button disabled={busy || !sessions} onClick={() => void revoke({ kind: "all" })}>Revoke all sessions</button>
      </div>
      {sessions === null ? (loading && <p>Loading sessions…</p>) : (
        <SessionList sessions={sessions} busy={busy} revoke={(id) => void revoke({ kind: "one", id })} />
      )}
    </>
  );
}
