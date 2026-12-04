# Codex storage observation experiment (#268)

A dedicated Linux App Server measurement tests whether `config/read` can stand
in for the storage a running owner holds. The probe has no queue, wake, turn,
shared-daemon, or runtime-guard changes.

## Codex 0.173.0 at the integrated 1.6.3 base

Linux aarch64, Python 3.12.3, Codex CLI 0.173.0. The native binary SHA-256 was
`873b852e63cd9f3b0fb7da3f7429c74ab5fd8a5b0fb84f8d227f517da031415a`.
Each observation paired one new `config/read` response with an independent
snapshot of the owned process's Linux descriptor table. The live-change
result is a sample after the configuration response, not a long-run observation.

| Fixture case | Open state database | Config readback |
| --- | --- | --- |
| Default | Fixture account directory | null/absent |
| Environment points to A | A | null/absent |
| Environment points to A, user config points to B | B | B |
| Live change from user config A to B | A before and after | A before, B after |
| Restart after the same config change | B | B |

The A/B result reproduces the central counterexample described in
[openai/codex#55768](https://github.com/openai/codex/issues/55768).
The generated 0.173.0 experimental schema exposes `codexHome` on
`initialize` and thread ID/input/client ID on `thread/queue/add`. The
inspected request has no field for an expected live storage identity. To
inspect those declarations, run
`codex app-server generate-json-schema --experimental --out /private/schema`
and check `v1/InitializeResponse.json` and `v2/ThreadQueueAddParams.json`.

An open descriptor is local laboratory evidence. A config response or a path
cannot establish the same store at enqueue time. The current CLI guard refuses
recognized relocation declarations in the layers it inspects. This experiment
leaves that contract in place. Ordinary or reused owners, managed/project
layers, macOS, Windows, and actual queue routing remain outside this run.

## Reproduce

Requires Linux procfs, Python 3.11+, a trusted native Codex 0.173.0 binary,
and an existing owner-only scratch directory outside a checkout.
Use a dedicated test host or isolated VM when
checking policies outside the fixture directory.

```sh
python3 -m unittest discover -s experiments/codex_storage
python3 experiments/codex_storage/probe.py --codex /path/to/codex --temp-root /private/scratch
```

The subprocess receives fixture-only account and working directories and a
credential-free environment. The script refuses `/etc/codex` and
`/etc/openai` when present, and sends only metadata requests. On the test host,
OS network/mount namespace isolation was unavailable. The experiment therefore
makes no claim about confinement against arbitrary code, other startup layers,
or a malicious native executable.
