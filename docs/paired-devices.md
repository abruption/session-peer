# Paired devices and private relay (v1.0)

Abruption retired its hosted Relay at `relay.abruption.dev` on 2026-11-27. Its admission and connection endpoints return `410 Gone`. Use Direct over reachable private TCP or a relay you operate. [Retirement notice](https://github.com/abruption/session-peer/issues/413)

## Guided connection setup (explicit opt-in)

`session-peer setup` explains local/SSH and Relay choices without installing
anything. Local/SSH needs only the ordinary standard-library CLI. Relay requires
Unix Python 3.11+ and optional `[relay]` dependencies, not Node.js. Missing extras
produce original-manager guidance (or a separate environment for standalone),
never an implicit install or manager switch. A skill/plugin does not install the
runtime or hosted service; no public-service availability is promised.

```bash
session-peer setup
session-peer setup --mode local
session-peer setup --mode ssh --host worker
session-peer setup --mode relay --interactive --role receiver
session-peer setup --mode relay --interactive --role client --no-browser
```

Run the Relay guide on both ends. It asks separately before initialization,
browser/headless login, named enrollment, policy/invitation creation and pairing.
Explicitly trust the client's principal from its init result, choose the current
native target and executable/home, and review the generated policy. Default:
`list` for that one peer/target; `send` is a separate choice. Securely transfer
the private invitation within ten minutes. Enrollment is not pairing; pairing
is not native agent approval. Setup never sends a test message.

For headless operation, use `--action init|login|enroll|policy|invite|pair|ready`
and `--apply` for each action; required peer/target/path/route options are in
`--help`. `plan`, `targets`, and policy preview without `--apply` do not construct
Store, initialize keys/DB/journal or migrate state. Database inventory is a
checkpointed diagnostic view, not current authorization. Receiver locks and
known service files are reported, but arbitrary service discovery is incomplete.
No existing service is changed. A policy is created as a new 0600 private file,
or an identical file is reused; a different existing policy is never overwritten
or broadened. Selection is rechecked before applying, not a permanent native
session-incarnation guarantee.
An incomplete existing identity/database or missing active rotated key requires
manual recovery, even for approved initialization; setup will not reconstruct it.

The private `setup.json` durably retains the original enrollment UUID, name,
server, key identity and exact registration payload before the request. After interruption/lost response,
explicitly resume `enroll` with the same state/name: the existing API reconciles
that same operation, never silently creates another mutation. Changed intent or
identity or payload (including certificate PEM formatting) is refused before network access. Expired login needs explicit `login` again while retaining
the UUID. Ambiguous invitation creation blocks for operator reconciliation.
The displayed receiver command runs in the foreground; `--action receiver --apply`
uses the same lifetime until Ctrl-C or `--seconds`. No autostart/service
or profile is installed; existing launchd/systemd management stays separate.
`--action cancel --apply`, EOF and Ctrl-C stop setup waiting, not committed
enrollment or original messages. Keep state/policy/key directories 0700 and files
0600; do not share journals, tokens or invitation secrets. Client readiness uses
authenticated probe/list metadata only, not consumption/ACK, native approval or
availability evidence. No uncertain message is resent. Manual commands remain.

This optional Unix/Python 3.11+ transport carries requests to operator-defined
Claude, Codex or registered Antigravity endpoints. The usual local/SSH commands
stay dependency-free. This is an explicit CLI workflow; no mobile application,
NAT traversal, WireGuard tunnel or automatic public service is installed.

The receiver admits up to 16 direct and two Relay-attached connections before
device authentication, separately from its eight authenticated connections.
TLS must finish within two seconds, including network and scheduling delays.
After TLS, a cert-less bootstrap connection has another two seconds to complete
its single pairing request and response; authenticated request deadlines remain
45 seconds. These short deadlines may refuse a legitimate slow connection.
Eight idle or slow-TLS direct sockets leave room for paired direct and Relay
requests. Saturating all 16 direct pre-authentication slots can still refuse a
paired direct connection, and both reserved Relay slots can also saturate;
availability under arbitrary floods is not guaranteed. Admission creates no
handler task for an excess socket or once receiver shutdown starts. Aggregate
admission counters retain refusals and cleanup failures without identities;
opt-in `receiver_admission` events report fixed counters and allowlisted reasons
at most once per minute. No automatic application retry is enabled.

<a id="one-time-pairing-links-v13-candidate"></a>

## One-time pairing links (v1.3.0)

The link workflow below is available in v1.3.0. Both endpoints need the new `pairing-offer-v1` protocol. Existing private invitation files remain supported. This feature uses the existing Unix Python 3.11+ relay extra; it adds no Windows support, broker, web page, public listener or hosted service.

First initialize each endpoint and exchange their public identities through a trusted channel. `device rotation-status` shows the current key fingerprint as well as the stable device principal. These may differ after rotation. Review the receiving target policy separately: pairing does not grant access to every session, change native approvals or authorize agent execution.

On the receiver, explicitly confirm its identity and the intended client's current key, then display the link on the controlling terminal:

```sh
session-peer device offer --state /private/device-state \
  --peer-key CLIENT-CURRENT-64-HEX-KEY --direct PRIVATE-IP:3770 --show-link
```

Transfer the long `session-peer://pair/v1#...` link privately. On the client, enter it at the hidden terminal prompt; never place the link after `--link` or elsewhere in command arguments:

```sh
session-peer device pair --state /private/client-state --link --route direct
session-peer device offer-status --state /private/device-state --offer-id OFFER-UUID
session-peer device offer-cancel --state /private/device-state --offer-id OFFER-UUID
```

The client verifies that its own current key matches the bound client key and asks for the receiver's current fingerprint obtained independently, before showing the candidate receiver identity or routes. Only a matching entry reveals both identities and routes for final confirmation. This avoids inviting users to copy an untrusted candidate from the prompt, but cannot prove where they obtained their input. A link cannot authenticate its own claimed identity. Confirmation precedes trust staging and network access; the receiver also rechecks the confirmed client identity atomically when creating the offer. Without a usable controlling terminal, the link workflow refuses rather than echoing a secret or accepting an automatic approval. Guided setup offers a link/private-file choice and uses the same confirmation path; the existing file commands remain available for automation.

The intended principal/generation is derived from an exact active local key anchor, or fingerprint/generation zero for a new key. A known pending, retired or revoked key is not treated as new. A rotated receiver or client without the required existing binding is refused in this workflow; a typed fingerprint cannot manufacture a stable principal's authority. Use the existing trusted-file/recovery procedure where appropriate, not copied private keys or device state.

### Lifecycle and interruption

An offer carries a 256-bit secret, expires after ten minutes according to the receiver's system clock, and is bound to one intended current key. Its states are open, reserved, consumed, cancelled and expired. Reservation, authenticated invitation-bound commit, cancellation and expiry are serialized in the receiver database. A second invitation cannot take over an owned pending reservation, and an already paired device is never downgraded to pending. Cancellation removes only that offer's pending trust, not pre-existing key anchors or a completed pairing. After completion, use the existing explicit `device revoke --peer RECEIVER-OR-CLIENT-PRINCIPAL` on the relevant endpoint to revoke trust.

Only a saved intent matching the offer ID, protected envelope digest, receiver principal/key and current client key can reconcile an interrupted completion. An expired link entered without that matching history is refused before networking. Expired reconciliation can only obtain the already-consumed result through authenticated commit; it cannot prepare again, renew the offer or undo revocation. After the receiver prunes that receipt, exact-offer reconciliation is unavailable even if the receiver still considers the peer paired. This release does not reconstruct historical receipts or provide a late-repair command. Preserve both endpoints' state and seek an explicit operator recovery plan; blindly revoking a key can make recovery harder. No native message is sent or automatically retried.

Creation is limited to five offers/minute and eight active offers. Prepare attempts are persistently limited to 32/minute globally and eight/minute per offer; failed guesses count. The global limit also applies to existing private-file pairing. A full bucket is not updated or extended by rejected attempts. Unknown IDs allocate no per-ID state. Terminal receipts are retained for seven days, with a 1,024-offer cap; eligible offer metadata and invitations are pruned together. Limits can temporarily refuse legitimate pairing, including under unauthenticated load; already-paired native requests do not use these prepare buckets. These are resource limits, not identity or delivery evidence, and assume a trustworthy receiver clock. The receiver checks expiry immediately before trust-changing decisions; durable commit can finish later. Client clock skew can reject earlier.

The client also caps exact-intent records at 1,024 without silent eviction; an existing matching intent may still resume at capacity. This initial implementation has no automatic pruning or explicit client-intent cleanup command: unlike receiver receipts, records are not removed after seven days, so new link pairings can eventually be refused. A full history refuses new intents with `pairing_intent_capacity` rather than discarding reconciliation evidence. During an upgrade, an old pending file-based reservation is adopted only when one live invitation, certificate, active key and expiry prove its ownership. Ambiguous or unprovable live pending state is preserved and refused for operator reconciliation, not silently reassigned. Provably expired pending trust can be retired transactionally while preserving key anchors; paired and revoked peers are not removed. A different live file invitation cannot take over a pending reservation, so changing invitations may require waiting for expiry. Do not erase the device database or retry an original native message to work around a refusal.

If guided offer creation stops after confirmation, the private setup journal retains a public offer ID before database creation. A definitive creation refusal is retryable. For uncertain outcomes, use the explicit setup status/cancel actions below; they can use the saved ID if the option is omitted. Missing history is unknown, not proof of non-creation: a receipt may have been pruned. Status keeps waiting; explicit cancellation of a missing saved ID stops only local waiting, not remote authority or paired trust. The returned ID remains in the current journal until a new explicitly confirmed creation replaces it; this is not a permanent audit log. A known active offer remains pending until explicit cancellation, and a retained terminal result resolves that intent. A different ID cannot clear it. A caught manual display failure also returns its public ID for status/cancel; only the guided journal survives a process crash. No action automatically creates another offer or reprints its secret.

Restored/quarantined state remains recovery-gated before expiry cleanup, pruning or quota writes. Its offer status is historical diagnostic evidence only, not current authority, and cannot resolve guided setup. Pairing mutation and cancellation are refused while the fence is present; recovery remains a separate explicit procedure.

```sh
session-peer setup --mode relay --state /private/device-state --action offer-status --offer-id OFFER-UUID --apply
session-peer setup --mode relay --state /private/device-state --action offer-cancel --offer-id OFFER-UUID --apply
```

### Threat model and secret handling

There is no rendezvous broker or short numeric code. The bounded custom-URI envelope carries the existing invitation and intended public key; it is not fetched or opened in a browser, and no OS URL handler is installed. The link is a credential: terminal recording, clipboard history and browser history can retain it even though its payload follows the URI's `#` fragment delimiter. Never paste it into an address bar, logs, analytics, chats with untrusted participants or issue reports. Ordinary JSON, diagnostics and setup journals do not contain the link or raw secret; a private intent may retain only its protected digest and public identity context.

Existing pinned end-to-end TLS and client private-key possession remain mandatory. A compromised intermediary can delay, replay or deny service and observe routing metadata, but receives neither endpoint private keys nor agent-message plaintext. Replacing a receiver certificate fails independent fingerprint confirmation. A leaked genuine link cannot authorize a different client key. Knowledge of the intended public certificate may permit reservation/denial of service, but not possession proof or native access. Endpoint/private-key or trusted-confirmation-channel compromise is outside this protection. No new hosted availability, consumption, ACK or exactly-once guarantee is claimed.

## Connection failures and safe setup retry

`no_authenticated_route` retains `retryAllowed:false` and
`consumptionConfirmed:false`. Its additive `routeFailures` array identifies each
failed route's final `stage`, allowlisted `reason`, and `attempts`. The bounded
`attemptHistory` preserves each attempt's stage, reason and `elapsedMs`; HTTP
refusals may include `httpStatus`, and WebSocket closes may include `closeCode`
and `closeSource` (received or sent).
Control, admission, upgrade, attach, peer TLS and probe failures remain distinct
without logging URLs, credentials, exception text or message bodies. A successful
second setup attempt has `setupDegraded:true`, `setupAttempts:2` and
`setupFailureHistory`; it is not a clean stability pass.

Only a **control or admission timeout before WebSocket upgrade** gets one
additional Relay connection attempt, after 0.5 seconds. Attach, peer TLS and
probe timeouts are not retried. WebSocket upgrade timeouts are also not retried:
the origin may have paired a receiver even if the 101 response was lost. A
retry obtains a fresh admission ticket and
channel; it does not reuse a spent ticket or repeat an agent message. HTTP
refusals, authentication/certificate errors and unknown failures are not retried.
Direct-path selection can still cancel the Relay attempt. After application
submission, a lost response remains `unknown`, with no resend or route failover.
This bounded mitigation is not proof that a public-edge outage is fixed: repeat
real ACK and long-running validation after deployment before closing a gate.

The receiver emits at most one sanitized `relay_connection_failed` warning per
minute; a close consistent with ordinary idle expiry is treated as lifecycle,
not a failure warning. `device serve --diagnostic-events` and
`relay serve --diagnostic-events` opt in to metadata-only stderr lifecycle events
(room/attach/close stages, durations, allowlisted reasons and close codes). They
are off by default; events never contain device identity, room name, URL,
headers, credentials or payload. Relay metrics include additive
receiver-first/client-first room-open and pair,
per-leg attach-send and expiry counters. Sending an attach notice is not proof
that the client received it. A WebSocket close near 60 seconds is only
`idle_expiry_like` from the receiver's perspective, not proof of server cause.
`receiverWsAgeMs` measures how long the receiver waited before pairing; it
cannot prove that its connection was healthy. Compare room-pair time with the
receiver's `attach_received` and peer-TLS events before inferring a stale leg.
`stream_close.closeCode` is the code received from the remote endpoint;
`1006` means no close frame was received (a possible stalled leg).
`peer_closed` means the Relay closed this leg after its counterpart ended;
`remote_going_away` means the remote endpoint sent 1001 without a Relay-initiated close.
`receiverRoleBusy` and `clientRoleBusy` count refused duplicate legs for the same
room; a rising receiver count can mean the Relay still holds an old leg while the
receiver reconnects.

Opt-in Relay and receiver lifecycle events include `eventTimeUtcMs` (UTC Unix
milliseconds). Each client Relay setup attempt uses a fresh random UUIDv4
`attemptId`, returned in success or per-attempt failure metadata. An upgraded
Relay records that ID on paired-room events and echoes it in the attach notice
to an upgraded receiver; its `attach_received` and peer-TLS events record the
same ID. The ID is unrelated to identity, room name, request ID, or message
contents; it does not change authorization or make a send retry-safe. To
attribute a failure, match an exact `attemptId` to **one** Relay room and **one**
receiver leg, then compare their UTC times with clock skew in mind. If any leg
is missing, duplicated, or running an older version, record the attempt as
`unattributed` instead of inferring a match from timing or aggregate counters.

For a recurring public-path stall, an opt-in Relay `stream_close` event also
reports each leg's `ingressFrames`/`ingressBytes` and
`egressCompletedFrames`/`egressCompletedBytes`, with first and last UTC frame
times. These count opaque encrypted WebSocket frames, not messages. An egress
completion means the Relay's socket send returned; it does **not** prove
Cloudflare, the receiver, TLS, or the application consumed those bytes. Compare
both roles under the same room and `attemptId`, then the receiver events. Missing
events or ambiguous matches remain `unattributed`; counters alone cannot assign
fault to Cloudflare, OCI, or an intermediate hop. Keep opt-in logs private and
bounded because even metadata timestamps and frame sizes reveal activity.

A receiver whose waiting room stayed open for at least one second and was then
closed normally by the Relay reconnects after 0.5 seconds instead of escalating
its backoff. Other failures, and rooms closed within one second, still back off
exponentially up to 5 seconds. Relay legs use a 10-second WebSocket ping interval
and timeout on both endpoints, so a stalled leg is detected in about 20 seconds
rather than about 40. These reduce reconnect gaps; they do not repair a stalled
network path.

### macOS Direct listener checks (#341)

This section describes the Direct listener diagnostics published in v1.3.2. The `device serve` startup `ready:true` confirms local listener setup only. The change adds `directReadyConfirmed:false`; older receivers may omit the field. TCP connect, startup readiness and successful peer TLS are separate observations. A TLS handshake may be the unauthenticated pairing bootstrap, so it does not itself establish pairing, native-target access or ACK. Existing paired setup readiness uses authenticated probe/list requests.

With `--diagnostic-events`, the change emits `direct_transport` lifecycle records. The `phase` is `accepted` for entry into the TCP callback or `peer_tls` for handshake success/failure. Bounded per-receiver counters are `accepted`, `tlsCompleted` and `tlsFailed`. Monotonic throttling allows at most one record per phase per 60 seconds: at most two per minute, with TLS successes and failures sharing the same phase limit. Normal closing attempts one additional `summary` snapshot, including zero counts; repeated closure does not emit it again. This is a shutdown snapshot, not a heartbeat or lossless event history. Counts need not balance because of admission refusals, unfinished/cancelled handshakes and saturation. Best-effort Direct records contain no endpoint addresses, peer IDs, message data or exception text. Missing records alone do not prove that no connection was accepted.

Before the firewall alert was approved, in isolated tests on 2026-10-27, pairing against Homebrew Python 3.14.9 receivers timed out at the client's TLS phase with `peer_tls/timeout` in both directions; explicitly testing `0.0.0.0` did not fix it. A python.org Python 3.13.7 receiver on one Mac completed pairing and an authenticated probe from the other. The reverse direction succeeded only with a separately selected, short-lived private TCP forwarder into a loopback TLS receiver. That forwarder passed opaque TLS bytes without terminating TLS. These are different tested topologies, not universal support or a proven macOS/Tailscale/Python root cause. See [#341](https://github.com/abruption/session-peer/issues/341) for the scoped observations.

After the owner allowed incoming connections for `Python.app`, both Macs completed direct pairing and an authenticated probe using the original released v1.3.1 Homebrew Python 3.14.9 runtime, tailnet bind addresses and the same per-machine ports as the earlier failures. These runs used fresh test identities, no forwarder or alternate interpreter, and zero native calls. This before/after result supports pending macOS Application Firewall consent as the cause of this incident; the diagnostic PR did not repair the network path.

[Apple's firewall guide](https://support.apple.com/en-euro/guide/mac-help/mh34041/27/mac/27) explains that incoming attempts are denied until the alert is answered. When an expected receiver triggers this prompt, its owner should verify the actual Python application and explicitly allow it if intended. Keep the firewall enabled, the selected private bind, pinned TLS and receiver policy; the permission does not grant native-agent access.

Record the actual running Python image/distribution, macOS version, Tailscale version/variant, bind address and whether the check is self-connect or remote. A reported firewall permission is not end-to-end readiness. Do not automatically widen a listener to `0.0.0.0`, change firewall/access policy, switch runtimes or infer a supported forwarding configuration. Preserve `pending` state and `retryAllowed:false` after uncertain pairing; an independent fixture does not authorize retrying that state or clearing it.

Event counts are bounded; the existing synchronous stderr logger does not impose a hard deadline on a blocked output sink.

## Install

Install session-peer v0.9.0 or later from PyPI in an isolated environment on both devices:

```sh
python3 -m venv ~/.local/share/session-peer-relay/venv
~/.local/share/session-peer-relay/venv/bin/pip install 'session-peer[relay]'
```

The relay extra is available on PyPI starting with v0.9.0. Package publication
does not guarantee availability of any hosted relay. Use the installed
`session-peer` executable below. Management commands (`device`/`relay`) emit JSON.
Do not mix Python environments with different package versions.

## Identity, policy and pairing

On each endpoint:

```sh
session-peer device init --state /private/device-state
```

The returned `device` is its public certificate fingerprint. Each device retains
its own private key; never copy that key to the relay or the other endpoint.
Use new private state directories (0700). Existing insecure files/directories are
rejected instead of silently chmodding user data. This database is session-peer's
own device journal; it is not a Codex conversation DB or ontology vault DB.

On the receiving machine create a 0600 policy file. Replace the client fingerprint,
agent target and home with independently discovered values. For example:

```json
{
  "targets": {
    "review": {
      "agent": "codex",
      "target": "codex:FULL-THREAD-UUID",
      "codexHome": "/home/alice/.codex",
      "codexBin": "/home/alice/.local/bin/codex"
    }
  },
  "peers": {
    "CLIENT-64-HEX-FINGERPRINT": {
      "capabilities": ["list", "send"],
      "targets": ["review"]
    }
  }
}
```

Claude bindings use `agent: claude` and an exact session name/PID without a home.
Antigravity bindings use `agent: antigravity`, `target: antigravity:UUID` and
`antigravityHome`; first register the TUI using [its bridge procedure](antigravity.md).
The receiver runs as the account that owns these agent sessions. Do not run the
receiver as root merely to reach another user's session.

Pairing proves possession of the device key. **It does not grant native agent
access**: the receiving policy must separately allow the fingerprint, operation
and target alias. Peers cannot supply an executable, home, wake flag, SSH destination
or arbitrary native command arguments. Policy changes take effect after restarting
the receiver. Limits: eight configured targets and 128 policy devices.

A receiver started by launchd or systemd inherits the service manager's minimal `PATH`, not your login shell's. For a macOS/Linux Codex target, either add the target TUI's `codex` directory to the receiver service's `PATH` (for example, launchd `EnvironmentVariables.PATH` or systemd `Environment=PATH=...`) or set the operator-owned binding's `codexBin` to an absolute path ending in `codex`, such as `/opt/homebrew/bin/codex`. The receiver validates a regular executable and resolves symlinks to their actual target at startup; `codexPython` is not used for Unix Codex. The target must still pass the normal live-writer and home checks. Under the same receiver environment, run `send --dry-run` before a real send: a missing binary is refused as `codex_executable_not_found` before submission. Never automatically retry an unknown outcome.

## WSL receiver for native Windows Codex

Run the receiver in WSL2 when the Codex session and CLI run natively on the same
Windows workstation. The operator policy, rather than the paired peer, fixes both
the mounted state home and executable:

```json
{
  "targets": {
    "windows-review": {
      "agent": "codex",
      "target": "codex:FULL-THREAD-UUID",
      "codexHome": "/mnt/c/Users/alice/.codex",
      "codexBin": "/mnt/c/Users/alice/AppData/Local/Programs/OpenAI/Codex/bin/codex.exe",
      "codexPython": "/mnt/c/Python313/python.exe"
    }
  },
  "peers": {
    "CLIENT-64-HEX-FINGERPRINT": {
      "capabilities": ["list", "send"],
      "targets": ["windows-review"]
    }
  }
}
```

`codexHome` must be an absolute WSL path on a mounted local Windows drive and
`codexBin` must be an absolute, executable regular file named `codex.exe`.
`codexPython` is also required: select an installed native Windows Python 3.9+
interpreter named `python.exe`, not a Microsoft Store execution alias. Both
executables must be non-symlink files controlled by the operator.

The receiver uses fixed `/usr/bin/wslpath` arguments and streams its standalone
core into that native interpreter, without constructing a shell command. Native
Python reads the Windows SQLite/WAL state and verifies the native writer lock,
unique owner, same-user SID, process creation time and Codex executable identity.
It does not open that database through Linux SQLite or bypass writer checks.
Inactive, ambiguous or uninspectable writers fail closed. Existing WSL bindings
must add `codexPython`; missing or invalid interpreters are rejected with
`native_windows_python_required` or `invalid_codex_python`.

Linux/macOS targets omit `codexPython` and may set `codexBin` as described above. Native Windows clients continue
to use the ordinary local CLI; this adapter is for a WSL receiver targeting
Windows Codex. Successful submission reports `consumptionConfirmed: false`;
only an independently observed reply proves consumption. Never retry an unknown
send automatically, including after a policy or receiver upgrade.

Native local CLI support does not imply support for every native Windows SSH
shell. Source-streamed SSH requires working python3 and a POSIX-compatible
remote shell; a Windows Store execution alias is insufficient. Use the native
CLI locally or a WSL SSH endpoint with Python installed.

Start a direct receiver (loopback by default; choose a reachable private interface
for another machine):

```sh
session-peer device serve --state /private/device-state \
  --policy /private/receiver-policy.json --bind PRIVATE-IP --port 3770 --seconds 3600
session-peer device invite --state /private/device-state \
  --direct PRIVATE-IP:3770 --out /private/invitation.json
```

Transfer the invitation through a trusted channel into a private file on the
client, then run within ten minutes:

```sh
session-peer device pair --state /private/client-state \
  --invite /private/invitation.json --route direct
```

An invitation has a one-use secret and a pinned receiver certificate. A pending
pair can reconcile a lost commit response by proving the same device key. Certificate
substitution fails. Delete invitation files after pairing; they contain a secret.
IPv6 direct addresses use `[address]:port`. Direct access requires TCP reachability;
there is no automatic router, firewall, VPN or NAT configuration.

## Provision a private relay

On a trusted administration machine:

```sh
session-peer relay provision --out /private/new-room --room personal
```

This creates `accounts.json` (admission hashes), `receiver.token`, and `client.token`.
Keep each token in a 0600 file. Only hashes are installed on the relay server.
Distribute the receiver/client admission tokens separately from private device
identity keys. Tokens control relay admission; inner pinned TLS independently
controls pairing and native access. The relay never gets endpoint private keys.

```sh
session-peer relay serve --accounts /private/accounts.json \
  --bind 127.0.0.1 --port 3769 --seconds 3600
```

For persistent Linux hosting, install the wheel into `/opt/session-peer-relay/venv`,
store hashes in `/etc/session-peer-relay/accounts.json`, and adapt the reviewed
[systemd template](../deploy/examples/static-account/session-peer-relay.service). Validate it with
`systemd-analyze verify` before enabling. The template runs with a dynamic user,
no capabilities, inaccessible homes, read-only system, private temporary directory
and explicit resource limits. It is for the **blind relay**, not the native receiver;
the latter needs its agent-owned runtime paths and sockets.

Put the loopback relay behind an HTTPS/WSS reverse proxy on a dedicated hostname:

```caddyfile
relay.example.com {
    reverse_proxy 127.0.0.1:3769
}
```

This example is not an instruction to reload an existing production Caddyfile.
Use the deployment's existing certificate/DNS policy, validate the exact diff,
check existing WebSocket users, and plan rollback. Reloads/edge updates can close
connections. No token belongs in a URL/query. Avoid header/body debug logs.
A proxy sees IP, hostname and admission metadata, while application messages and
pairing secrets remain inside endpoint TLS1.3. Do not disable outer TLS validation.

Start the receiver with `--relay wss://relay.example.com/v1/connect` and
`--admission-file /private/receiver.token`, then create an invitation with that
`--relay` URL (and optionally `--direct`). The client can pair using `--route relay`
and `--admission-file /private/client.token`. Cleartext `ws://` is restricted to
loopback for isolated testing. Receiver readiness output confirms its local listener;
`relayReadyConfirmed: false` intentionally does not claim end-to-end relay readiness.

## List paired devices together

Run `list --paired` to query only paired receivers in one existing private state directory. This explicitly contacts multiple devices. Local sessions are excluded. Use `list --device` for one receiver. Plain `list` and `--all` keep their existing scope.

```sh
session-peer list --paired --device-state /private/client-state --device-route direct --json
```

Each receiver applies its own list policy. Results group the permitted target aliases by device and route. Use `--agent` to filter them. Route selection supports `--device-route` with `auto`, `direct` or `relay`. Only use `--relay-admission-file` with a common relay endpoint. Use single-device discovery for saved logins. The command performs no pairing, login, send or wake.

Up to 16 receivers are queried, two at a time, with up to 10 seconds per peer, 30 seconds overall and 2 seconds of cleanup. The command reports up to 256 sessions per peer and limits JSON output to 256 KiB. `complete` is false if a peer failed or results were omitted. The exit code is 0 for a complete result, 1 for an incomplete result and 130 for interruption. Keep successful rows and check each peer's `status` before interpreting an empty list.

The snapshot reader accepts a local state database and sidecars totaling up to 64 MiB. It compares two reads and lets SQLite open a temporary private copy of the database and WAL. The copy is removed before network access. An unstable or unsafe snapshot is refused. The receiver's current policy determines access.
The command requires Python 3.11+ and the `relay` extra on a supported POSIX system. Each worker uses a private directory under `/tmp` for the short-lived SQLite copy. It excludes identity key and login files. A forced system shutdown can leave a private copy behind. During a request, a shared lock protects the selected identity, so a concurrent rotation or restore may report busy. Each requested route is checked again before listing. A list result is a point-in-time observation. It supplies no evidence of message receipt.

## List, send and reconcile

```sh
session-peer list --device RECEIVER-FINGERPRINT --device-state /private/client-state \
  --relay-admission-file /private/client.token --json
session-peer send --device RECEIVER-FINGERPRINT --device-state /private/client-state \
  --relay-admission-file /private/client.token --device-route auto \
  --to review --message 'Please inspect the proposed change' --json
```

`--to` is the allowed target alias from the receiving policy, not an arbitrary native
UUID or shell command. `--agent` filters allowed list results. Device routing is
exclusive with `--host`; native-home/binary/SSH options belong in the receiving
policy and are rejected on paired requests. `--wake` and explicit SSH Reply-To are
unsupported here. The descriptive From header is retained, but no automatic paired
Reply-To route is advertised. MCP device destinations are not implemented in this
beta; its existing local/SSH policy remains unchanged.

Auto routing races authenticated readiness probes, preferring direct if both finish
together. It sends the application request on **one** chosen connection. It never
fails over and resends after an uncertain submission. Set `--device-route direct`
or `relay` to force a path. Messages are limited to 32 KiB UTF-8 after the envelope.
`--dry-run` resolves the configured native target without native submission.

The 32 KiB limit counts UTF-8 message bytes including the sender envelope. The
complete escaped application JSON must also fit 64 KiB; the internal worker JSON,
including operator-owned binding paths, must fit 256 KiB. Escaping-heavy text can
hit the application limit below 32 KiB. Known oversize requests are `refused`
before application writes or native journal intents; an uncertain later I/O
failure remains `unknown` and never authorizes automatic resend.

`submitted`/`queued` remains distinct from consumption. `consumptionConfirmed` is
always false; a model ACK must be independently observed. Native operations run in
bounded subprocesses so they cannot block admission/revocation. A durable request
intent is committed before the native effect. Same request ID and canonical target
binding/body returns its recorded outcome; changing the target/body conflicts.

Use `--request-id UUID` to preserve an attempt identifier. After a lost response,
query the original ID instead of generating a new one:

```sh
session-peer device status --state /private/client-state --peer RECEIVER-FINGERPRINT \
  --request-id ORIGINAL-UUID --admission-file /private/client.token
```

`unknown` (including receiver/worker crash) never permits automatic reexecution.
This is at-most-once execution attempts, not exactly-once consumption. The journal
caps at 10,000 requests and refuses further new submissions when full. Do not delete
pending entries or clear the journal to retry unknowns. The v1.0 CLI does not
automatically rotate this journal or manage long-running fleets; operators must
plan capacity and retention without discarding unresolved outcomes.

## Revoke, restart and recover

```sh
session-peer device peers --state /private/device-state
session-peer device revoke --state /private/device-state --peer DEVICE-ID
```

Use the device ID shown by `device peers`. The current certificate fingerprint or a previous fingerprint recorded for the device also works. The `revoked` field reports the stored device ID, including on a repeated request. An unknown or ambiguous value returns a nonzero exit code. Run `device peers` again to confirm the device status is `revoked`.

Revocation prevents new authorized work and closes tracked channels. A native call
already accepted may finish; reconcile its ID. Receiver restart preserves identity,
pairing and journal. Relay restart drops connections; endpoints reconnect and acquire
fresh admission. Readiness probes must succeed before a new submission. Relay tickets
are short-lived and single-use; connections and frames are bounded. There is no queue
of plaintext/offline native requests on the relay.

Default foreground service lifetime is one hour; `--seconds 0` explicitly selects
persistent operation for a service manager. Stop with SIGTERM and wait for bounded
native shutdown before cleanup. Back up private state using a consistent SQLite
snapshot plus identity files, protect that backup, and never copy an active DB
independently of its WAL. Identity certificates last one year; expiry requires
planned new identity/re-pairing, not silently replacing a device pin.

The isolated live validation uses loopback/SSH tunnels; it does not establish VPN-off
public WSS readiness. Public pilot, restart/soak testing, and release gates are tracked
in [the active development plan](relay-development-plan.md).

### Updating a paired route

Keep the pinned identity and delivery journal when a paired device changes its
address. This replaces the saved routes; include every route you want to retain.

```sh
session-peer device routes --state ./client-state --peer RECEIVER_FINGERPRINT \
  --relay wss://relay.example.com/v1/connect
```

If you already have a paired device, use an authenticated Direct route when the receiver is reachable over private TCP. Update its saved routes with `device routes --direct`, then verify the destination with `list --device-route direct`. If the receiving identity has changed or been revoked, follow the re-pairing procedure.

A route change does not authorize a new identity or revive a revoked device.
See [public pilot evidence](relay-public-pilot-2026-09-17.md) for the bounded live
Antigravity test and remaining release gates.

<a id="first-hosted-relay-connection"></a>

## Connect to a self-hosted authenticated Relay

Use the Control origin and WSS address provided by the operator of your own Relay. The examples below use `relay.example.com` as a placeholder.

Relay requires Python 3.11+ on macOS/Linux (WSL for Windows) and the separately installed extra, not just a skill/plugin. For a new pipx installation, use `pipx install --python python3.11 'session-peer[relay]'`. Existing installations must use their original manager; standalone stays useful for local/SSH and needs a separately chosen Relay environment. Run the following on both endpoints with separate private state directories; replace `FULL-UUID` with a new operation UUID and retain it if the response is uncertain.

```sh
session-peer device init --state /private/device-state
session-peer device login --state /private/device-state --server https://relay.example.com
session-peer device enroll --state /private/device-state --name laptop --operation-id FULL-UUID
```

Create a receiver policy using the schema above and start `session-peer` `device serve --state /private/device-state --policy /private/receiver-policy.json --relay wss://relay.example.com/v1/connect --login --seconds 3600`. In another terminal create `device invite --state /private/device-state --relay wss://relay.example.com/v1/connect --out /private/invite.json` (also prefixed by `session-peer`). Securely transfer that invitation to the logged-in/enrolled client, pair within ten minutes with `session-peer` `device pair --state /private/client-state --invite /private/invite.json --route relay --login`, then inspect using `session-peer list --device RECEIVER-ID --device-state /private/client-state --device-route relay --relay-login --json`. Keep the receiver running. Enrollment is not pairing, and pairing does not grant native target permissions. Use a dry-run before sending; queued is not an ACK. Guidance never installs, logs in or retries automatically. A generic 403/404 or `no_authenticated_route` does not prove the receiver is stopped. Missing/expired login and explicit device-not-found evidence receive separate hints; uncertain sends must be reconciled, not resent.

The paired receiver adds the authenticated TLS certificate fingerprint outside the quoted message body. It identifies the paired device key, not a person or native agent session; a From or Reply-To claim inside the body cannot replace it. The final quoted body, fingerprint and warning must fit the 32 KiB limit before journal admission or native delivery. Reply-To is only as trustworthy as its surrounding frame: confirm third-party routes with the session owner. This framing does not bypass approvals or guarantee resistance to prompt injection.
