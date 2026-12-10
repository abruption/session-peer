import { useEffect, useRef, useState } from "react";
import { api } from "./api.js";

interface Device {
  principal: string;
  name: string;
  keyGeneration: number;
  revoked: boolean;
}

export function Devices() {
  const [devices, setDevices] = useState<Device[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [listError, setListError] = useState("");
  const [actionError, setActionError] = useState("");
  const [busy, setBusy] = useState("");
  const requestId = useRef(0);

  async function refresh() {
    const id = ++requestId.current;
    setLoading(true);
    try {
      const result = await api<{ devices: Device[] }>("/api/relay/devices");
      if (id !== requestId.current) return;
      setDevices(result.devices);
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

  async function revoke(d: Device) {
    if (!confirm(`Revoke ${d.name}? It will lose relay access.`)) return;
    setBusy(d.principal);
    setActionError("");
    try {
      await api<{ principal: string; revoked: true }>("/api/relay/devices/" + d.principal + "/revoke", {});
      setDevices((current) => current?.map((device) =>
        device.principal === d.principal ? { ...device, revoked: true } : device
      ) ?? null);
      // Starting a new refresh supersedes requests made before the mutation.
      await refresh();
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setBusy("");
    }
  }

  return (
    <>
      <h1>Your devices</h1>
      <p className="muted">
        Devices registered to your account. Register new devices from the
        session-peer CLI.
      </p>
      {actionError && <p role="alert" className="error">{actionError}</p>}
      {listError && (
        <div role="alert" className="error">
          <p>{devices === null ? "Could not load devices." : "Device list may be out of date."} {listError}</p>
          <button disabled={loading || !!busy} onClick={() => void refresh()}>Retry</button>
        </div>
      )}
      <section className="card">
        {devices === null ? (
          loading ? <p>Loading devices…</p> : null
        ) : !devices.length ? (
          <p>No devices registered yet.</p>
        ) : (
          <ul className="devices">
            {devices.map((d) => (
              <li key={d.principal}>
                <div>
                  <strong>{d.name}</strong>
                  <p className="muted">
                    {d.principal.slice(0, 12)}… · Key {d.keyGeneration} ·{" "}
                    {d.revoked ? "Revoked" : "Active"}
                  </p>
                </div>
                <button disabled={d.revoked || !!busy} onClick={() => void revoke(d)}>
                  {d.revoked ? "Revoked" : "Revoke access"}
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
