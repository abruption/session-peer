# First input on an owned App Server (#306)

Alongside the existing operator-owned TUI probe, a credential-free native experiment exercises one queue submission to a fresh,
idle, non-ephemeral thread with an empty turn array in its creation response.
The App Server client is a fixture rather than an interactive TUI.

## Native result

Linux aarch64, Python 3.12.3, Codex CLI 0.173.0. Binary SHA-256
`873b852e63cd9f3b0fb7da3f7429c74ab5fd8a5b0fb84f8d227f517da031415a`.

1. The fixture's owner advertised its private Codex home and exactly one loaded
   thread. Its queue was empty. Linux procfs showed the owner holding the
   fixture state database.
2. A fresh read-only query with active fixture WAL/SHM observed no row for
   that thread immediately before the one queue request.
3. The native queue accepted the request and echoed its client message ID.
   The loopback synthetic provider observed the input marker. The App Server
   emitted the synthetic reply marker on the same thread.
4. A later metadata query found the thread row. This observation provides no
   atomic claim about the instant of queue admission.

A separate metadata-only preflight control received RPC `-32600` from
`thread/turns/list` on the unsaved fixture thread and stopped before queueing.
The successful fixture used the original thread creation response and its
exclusive input ownership for the zero-prior-turn scope.

Current ordinary delivery still requires a saved match. Its refusal reason
depends on available writer evidence. The earlier interactive macOS result is
separate evidence. See [the #306 experiment](https://github.com/abruption/session-peer/issues/306#issuecomment-6138817991).
Already-running production owners, first turns in progress, account-backed
models, interactive TUI display, Windows and SSH are outside this fixture.
Broadening normal delivery still depends on [#268](https://github.com/abruption/session-peer/issues/268)
and [#180](https://github.com/abruption/session-peer/issues/180).

## Run

Requires Linux procfs, Python 3.11+, websockets 17.x, and the native Codex 0.173.0 binary.

```sh
python3 -m unittest discover -s experiments/codex_first_input
python3 experiments/codex_first_input/owned_fixture.py --codex /path/to/codex --temp-root /private/scratch
```

The fixture uses private per-run directories, a credential-free child
environment, a loopback synthetic endpoint, and an owned process group.
OS network namespace confinement was unavailable on the test host.
It refuses a missing, unreadable, or already-saved storage precondition.
It records explicit rejection, method/parameter mismatch, and ambiguous
submission independently. It never retries or starts a fallback turn.
