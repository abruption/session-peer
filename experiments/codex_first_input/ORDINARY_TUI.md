# Already-open ordinary blank TUI investigation

Date: 2026-10-13. Platform: macOS arm64. Installed Codex: 0.162.1.
Runtime reference: session-peer v1.1.1, b48144bdf2ad1569031562136f5a60e33780020e.

## Ordinary in-process TUI: negative result

An operator-owned `codex --no-alt-screen` was launched without a prompt, remote
endpoint, daemon override, or approval/sandbox override in an already approved
test folder. It reached its idle composer. No user message was entered.

The account's effective `daemon_auto_start` feature was false. Before and after
launch, `codex app-server daemon version` could not connect because the control
socket did not exist. The owned TUI held an exact UUID-named writer lock, but a
read-only lookup of that UUID in `state_5.sqlite` found zero matching thread rows.
The owned process's Unix sockets were unnamed socket pairs, not a discoverable
named external App Server endpoint.

Exactly one external official `codex queue --thread <owned UUID> --message
<fresh harmless ACK request>` was attempted. It returned exit 1 and RPC code
-32603: `failed to read thread: invalid thread-store request: no rollout found
for thread id ...`. The native TUI remained blank; no ACK was observed. There
was no resend, thread resume/start, or database mutation by the harness. The
TUI exited via `/quit` with exit zero and its owned PID was confirmed absent.

This refutes a general claim that an arbitrary already-open blank TUI can be
reached through the external App Server protocol in this tested configuration.
The UUID exists in memory and the writer lock, so failure is not proof that an
internal conversation identity does not exist. Nor is it a platform-wide
impossibility proof.

The earlier dedicated server/remote TUI experiment in RESULTS.md is a different
topology. Its positive result must not be relabeled as this ordinary-TUI test.

## Scope and safety

Only the owned native TUI was inspected and targeted. No credentials, environment
values, unrelated transcript bodies, global configuration, permissions, product
code, GitHub state, releases, or operating services were modified. Normal native
startup/queue shutdown may create native account metadata. Existing user sessions
were not terminated. Private UUID/PID evidence is not included in this report.

Official protocol reference: https://learn.chatgpt.com/docs/app-server

## Already-open ordinary TUI on a shared server: positive result

For a separate control, an exclusively owned foreground
`codex app-server --listen unix://<default-control-socket>` was started before
another ordinary `codex --no-alt-screen`. This second TUI had no `--remote`
argument, no initial prompt, and no feature/permission overrides. It attached to
the existing server and reached its idle composer. This does **not** retrofit the
first in-process TUI or move a running conversation between servers.

An independent external WebSocket client connected after the second TUI was
already open. The server had exactly one loaded thread; `thread/read` with
`includeTurns:false` (no turn-body read)
showed the expected cwd, idle status, and ability to accept direct input. A
read-only lookup immediately before submission still found zero stored rows for
the exact loaded UUID. The queue operation used that same ID, without
`thread/start`, `thread/resume`, or `turn/start`.
Only selected metadata was reported. This is not a claim that the general
`thread/read` API never returns preview text; this target was the owned blank
thread, and no unrelated conversation or transcript was read.

One `thread/queue/add` was accepted with `queuedSubmission`. The existing native
TUI displayed the external request and then the exact independently generated
reply `ACK CODEX-SHARED-EMPTY-306-8C2F`, reporting four seconds of work. This proves
first-input receipt in that already-open, shared-server-connected TUI. Queue
acceptance itself was not labeled consumption or ACK; receipt was a separate
direct PTY observation. It does not implement this transport in session-peer.

An initial read-only stdio-proxy probe timed out before initialization, with no
queue attempt. It was discarded; the successful inspection/submission used the
existing Unix-WebSocket harness with websockets 17.0 in a temporary isolated
environment. At that live-test stage the harness only gained an optional bounded
ASCII test marker; subsequent review-driven guards are described below.
No uncertain effect was retried.

Both test TUIs and the foreground server exited zero; their PIDs were checked
absent and the created logical/physical sockets disappeared. Server shutdown
logged a best-effort MCP session-delete HTTP failure; this was not silently
reported as an error-free shutdown. No managed daemon installation or updater
was started, and the pre-existing startup lock was preserved.

## Implementation evidence and conclusion

Read-only independent review of the exact upstream rust-v0.162.1 source supports
the observed distinction:

- [In-process client](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/app-server-client/src/lib.rs#L317): async mpsc worker, no external
  process boundary; [in-process server](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/app-server/src/in_process.rs#L515): InProcess transport and no
  remote-control handle.
- [TUI startup](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/tui/src/startup_orchestration.rs#L311): chooses a shared socket at startup when one
  exists, otherwise uses the applicable embedded/managed startup path.
- [Queue command](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/tui/src/session_queue_commands.rs#L95) accepts a UUID without saved name lookup,
  but submits through its selected server. [Queue processor](https://github.com/openai/codex/blob/rust-v0.162.1/codex-rs/app-server/src/request_processors/thread_queue_processor.rs#L253)
  requires that server's loaded thread or persisted history.

On macOS with Codex 0.162.1, the PTY showed receipt in the blank TUI attached
to the shared server. In the separate embedded TUI run the external client
could not connect. The source review above found no external transport for
that in-process client. The [revised history check](#server-owned-turn-evidence-instead-of-local-sqlite)
can refuse an unsaved thread before queueing. Reproducing receipt with that
check remains an open part of #306.

A product implementation must bind the selected endpoint, owner and target.
It must refuse unavailable embedded targets and must not create a substitute
session. The macOS trials leave Linux, Windows, remote machines, arbitrary
Orca TUIs, restart recovery and general production support unverified.

The harness's exclusive-server assumption, UUID/cwd/status checks and assertions
are experiment preconditions, not production PID/start-time/generation binding.
Its generic JSON decoding is not a substitute for session-peer's strict wire
validation. Do not run it with Python optimization or against a shared server
containing unrelated user work. The WebSocket dependency is test-only and is not
added to the Python core runtime. `experiments/` remains excluded from release
artifacts by the existing packaging rules.

## Review-driven harness guards

The supplied Codex home is canonicalized and must match the absolute
`codexHome` returned by `initialize` before any thread lookup. This binds the
account home, not the running server's effective SQLite location. The current
harness makes no direct SQLite access and does not use account-home rows for
freshness. Missing or mismatched server-home evidence
refuses the probe without queuing. A queue RPC rejection returns exit 1; malformed
error objects, non-integer codes or missing/non-string messages yield an unknown outcome once queue submission
has been attempted, without reflecting native error text or retrying. Timeout,
invalid JSON, invalid results, and transport failures after that boundary also
report `accepted:null`, `outcome:unknown`, and `retryAllowed:false`; after a queue
attempt, a validated RPC rejection alone supplies `accepted:false`. Runtime
preflight failures report `accepted:false`, `outcome:not_attempted`; argparse
usage errors retain exit 2 and usage output. An interrupted probe returns exit 130 while preserving the
same effect boundary. Both modes require explicit `ephemeral:false` before
turn-history inspection: a previously used ephemeral conversation may still
have no database row. True, null and missing values cannot establish this
precondition. Arbitrary result keys and native
error details are not reflected. The version guard remains
exactly 0.162.1, and Python optimization is refused up front.

The pinned [0.162.1 Thread schema](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server-protocol/src/protocol/v2/thread_data.rs#L224-L225)
declares `ephemeral` as a bool without an omission attribute. This is a static
source basis for requiring explicit false, not a fresh native serialization test.

Before the one queue attempt, the probe requests the selected
thread's `thread/queue/list` first page with `limit:1`. Only an explicit empty
`data` array and `nextCursor:null` pass. Missing, malformed, nonempty or paginated
responses refuse before any queue submission. This is a point-in-time check,
not an atomic expected-empty precondition: the native add API exposes no such
precondition. The exclusively owned server and no-other-input-producer setup
remain mandatory. No preflight can establish first-input status if another
producer races it. The queue-list API can return queued input bodies; this
harness neither prints nor inspects them beyond refusing a nonempty list, but
the parsed response exists in memory. It is not a body-free observation API and
must not be used on a server containing unrelated work.

### Server-owned turn evidence instead of local SQLite

The current harness requires `--allow-server-history-db-init` before connecting
in either mode. It checks the selected thread's metadata via
`thread/read(includeTurns:false)` and requires an explicitly empty `preview`,
the expected cwd, idle/direct-input state and persistent-thread flag. It then
calls `thread/turns/list` on that same server/thread with first-page `limit:1`,
`sortDirection:"desc"` and `itemsView:"notLoaded"`. Only explicit `data:[]`,
`nextCursor:null` and `backwardsCursor:null` pass. It repeats both metadata and
turn checks after the pending-queue check, before the single add attempt.
Nonempty, missing, malformed or failed evidence refuses before add; there is
no local-DB fallback or resubmission.

This replaces the stale-account-home DB inference: the evidence now comes from
the connected server's own history path, independent of where its SQLite
configuration points. The result reports `serverTurnsEmpty` and
`freshnessSource:"thread/turns/list"`, not `storedRowsBefore`. It does not report
or attest the server's startup SQLite identity or resolve its environment,
profiles, overrides, managed/system/project settings or cloud layers. No new
known-override parser or dependency on the unmerged #311 guard is introduced.

The pinned [turn-list handler](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server/src/request_processors/thread_processor.rs#L3073-L3286)
does not request `persist_thread` in this path. This is **not a globally
write-free operation**: the paginated history path can lazily open/create and
migrate a history database ([lazy open](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/thread-store/src/local/mod.rs#L293-L306),
[read-write initialization and migration](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/state/src/sqlite.rs#L296-L338)).
`inspect` is non-submitting, not a promise of zero server writes. No new native
history request was performed to test these guards. `includeTurns:true` is
never requested; that separate read path can explicitly persist a thread.

`itemsView:"notLoaded"` suppresses turn items rather than requesting the default
summary with user/agent messages ([projection](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server-protocol/src/protocol/turn_items_view.rs#L6-L31)).
This is still not a universal body-free API: preview and turn error metadata
can contain text in memory. They are never printed, and a nonempty preview or
turn list is refused without item inspection. Use only the dedicated owned
test conversation, never unrelated work or transcript files.

An empty response means only that the connected server reports no visible
turns at that instant. Rollback/compaction, server bugs or paginated live-event
projection can limit that evidence; the paginated path does not merge the same
active-turn overlay as the nonpaginated path. It is not proof of no historical
input ever, an atomic expected-empty condition or a general first-input API.
Idle/exclusive ownership and no competing producers remain mandatory, and the
check-to-add race remains. The historical native observations above were not
re-run with these revised guards.
For rollout-backed history the server may replay the full rollout before
pagination; `limit:1` is not a bound on server-side history work. The client has
bounded receive frames/timeouts, not a general server resource guarantee.

**Unmaterialized first-input targets may be unavailable.** The pinned
[history fallback](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server/src/request_processors/thread_processor.rs#L3514-L3571)
loads the live thread's history if no stored rollout is found, but missing
rollout resolution can produce an explicit
["unavailable before first user message" error](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server/src/request_processors/thread_processor.rs#L5942-L5952).
The harness refuses that response before add in either mode. It never converts
unsupported history into an empty snapshot or falls back to an account-home
DB. This safety correction may prevent reproduction of the original unsaved
first-input positive; a synthetic empty-server reply is not native availability
evidence. A supported empty-TUI proof route remains an open #306 gate. The
historical successful sends do not validate this revised path.

In queue mode the first JSON object describes only the initial snapshot.
Consumers must check the final object and process exit, because the second
snapshot can refuse while the earlier `serverTurnsEmpty:true` observation
remains in stdout. Neither an initial snapshot nor inspect success authorizes
a later submission without its own preflight.

A successful queue reply must contain a structured `queuedSubmission` with a
nonempty string ID and the exact submitted plain-text `input` and
`clientUserMessageId`. The explicit `text_elements:[]` matches the pinned native
text schema. Missing, null, malformed or mismatched fields after an attempt
remain unknown with no retry; merely finding the key is not acceptance. RPC
response IDs must match the exact integer request ID, not a bool or float.
See the pinned [queue request/response schema](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server-protocol/src/protocol/v2/thread.rs#L913-L959)
and [plain-text input schema](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/app-server-protocol/src/protocol/v2/turn.rs#L436-L445).
These checks were not retrospectively performed in the historical live runs.

Twenty-six synthetic WebSocket/adversarial account-home fixtures cover these boundaries,
including relative home paths, complete error validation on both RPC paths,
ephemeral/missing/null refusal, empty-queue preflight, submission echo validation,
exact RPC IDs and exactly one queue attempt on rejection or uncertain failure.
These are harness regression tests, not new native delivery, receipt, platform,
or production-support evidence. None of these review-driven guards were exercised
by another live native run. A failure during
connection cleanup may return a nonzero exit while preserving an already observed
acceptance or rejection; it never authorizes retry.
