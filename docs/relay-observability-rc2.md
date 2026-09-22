# RC2 diagnostic deployment — issue #161

This is an operator diagnostic patch, not a new published RC or a root-cause fix.
It changes neither retries, timeouts, authentication decisions nor close policy.

## Journal events

`relay_observation` JSON has revision `rc2-observe-v1` and `opened`, `attached`,
`closed` events. Filter on `event=closed` for termination statistics; intermediate
events do not predict the eventual close reason. A random connection ID and a
random waiting-pair ID correlate the two forwarding handlers. Neither ID is a
device identity, room identifier or credential. Strictly validated CF-Ray and
diagnostic UUID headers can link the event to the existing Caddy access log.

Only fixed stage/reason categories, timestamps, byte/frame counts and numeric
WebSocket close codes are recorded. No payload, exception text, URI, account,
fingerprint, cookie or authorization/proof headers are logged. Logging failure
does not alter forwarding. Events are bounded to at most three per connection;
the existing systemd journal rate limit still applies, so missing events are not
proof that a stage never happened.

`receivedFrames`/`receivedBytes` count binary frames accepted by the handler.
`sendAttempts` precedes `other.send`; `sendCompletions`/`sendCompletedBytes` follow
successful completion. First receive/send-attempt/send-completion offsets are
milliseconds since this handler started. These are not end-to-end ACKs, and a
failed send can already have partially written bytes.

Existing metrics retain their exact schema for the Control metrics validator.
`forwardedFrames`/`forwardedBytes` now count completed send operations, not failed
attempts or over-budget rejected frames. Even completion is not peer consumption.
Counters reset on restart; record the deployment boundary before comparison.

Auth state I/O/validation failures remain fail-closed and keep the existing 1008
close behavior, but have distinct diagnostic categories instead of being confused
with explicit authorization inactivity. Receiver-side TLS instrumentation is not
part of this server-only patch.

## Deployment boundaries

Deploy an immutable source overlay based on `v1.0.0-rc.2`, using the existing RC2
venv and dependencies with a dedicated systemd `PYTHONPATH` drop-in. Keep the
published release directory, current symlink, replay state, credentials and
Control/Caddy units untouched. Restart only the Relay once after validation.
This disconnects current Relay sockets; clients retain their existing reconnect
policy. Do not count that window as an unexplained transport failure.

Rollback: remove only the diagnostic drop-in, daemon-reload, and restart only
`session-peer-relay.service`; retain the overlay and journal as evidence. Check
loopback metrics, process status, and unchanged Control/Caddy PIDs. Never recreate
or delete replay state to recover from an installation error.

Record the exact patch hash/commit, overlay path, drop-in, old/new PID and restart
UTC in the deployment report. Persistent journal collection belongs to systemd,
not the interactive Codex session; exiting Codex does not stop these logs.
