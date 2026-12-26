# Test suites

The default test command stays dependency-free and offline:

```bash
python -m unittest discover -s tests -v
```

It discovers every suite below. Tests that require the optional relay or MCP
dependencies report a skip when those extras are not installed. No default test
uses a provider login, model call, public relay, or production mutation.

| Suite | Stable command | Ownership |
| --- | --- | --- |
| Core | `python -m unittest discover -s tests/core -t . -v` | CLI, messaging, SSH, diagnostics, compatibility |
| Adapters | `python -m unittest discover -s tests/adapters -t . -v` | Adapter registry and Antigravity bridge |
| Codex | `python -m unittest discover -s tests/codex -t . -v` | Queueing, home selection, writer evidence, wake |
| Relay | `python -m unittest discover -s tests/relay -t . -v` | Native transport, protocol, auth, lifecycle, capacity |
| Control integration | `python -m unittest discover -s tests/control_integration -t . -v` | Node/Python contract and backup snapshots |
| MCP integration | `python -m unittest discover -s tests/mcp_integration -t . -v` | MCP policy and stdio protocol |
| Distribution | `python -m unittest discover -s tests/distribution -t . -v` | Installer and exact wheel/sdist contents |
| Documentation | `python -m unittest discover -s tests/docs -t . -v` | Translation and repository-link contracts |

Install `.[relay,mcp]` before running the complete relay and MCP suites. The
control integration suite additionally requires `npm ci` in `control/` and
`SESSION_PEER_CONTROL_INTEGRATION=1`; without that explicit opt-in, the live
Node/Python fixture is skipped.

## GitHub Actions coverage

Core checks cover CPython 3.9 on Ubuntu 24.04, CPython 3.13 and 3.14 on
Ubuntu, and CPython 3.13 on Windows. The native steering fixture also runs on
Windows. The Linux package cells on 3.13 and 3.14 check wheel and sdist contents,
fresh installs, installed import origin, CLI version and help, and dependencies.

Linux also runs all four MCP profiles on Python 3.10, 3.13 and 3.14, Relay on
Python 3.11, 3.13 and 3.14, and Control on the current Node 22, 24 and 26 versions
and their supported minimums. The required `release gate` aggregates the
remaining workflow jobs. Check the run for the exact commit before release.

The first CI attempt for each pull request uses a group keyed by PR number.
GitHub cancels other runs in that group when a new one enters it. Main pushes
and reruns use run-ID groups, so rerunning an older commit does not compete
with a new initial attempt. Multiple attempts of the same run share its
run-ID group when rerun. GitHub does not guarantee dispatch order. If the
current PR head's run is cancelled, rerun that exact commit and verify its
`release gate` succeeded before merging. A cancelled run can report a failed
`release gate` because its required jobs did not all succeed. Cancel an obsolete
manual rerun explicitly if it is still consuming resources.

## Local macOS validation

Run the macOS checks on Apple silicon before releasing, and run the affected
groups when reviewing changes to macOS behavior. Start from a clean checkout
of the exact candidate commit. Use isolated Python environments, temporary
fixtures and fresh lockfile installs. Record the commit, macOS version,
architecture, tool versions, results and skips with the release evidence or
PR. Treat missing or failed macOS evidence as outstanding even when the GitHub
`release gate` is green.

| Coverage | Local checks |
| --- | --- |
| Core and adapters | On CPython 3.9, 3.13 and 3.14 install the test pins in `.github/requirements/test.txt`, plus `ssh-test.txt` on 3.13. Check generated source and run core, adapter, Codex, distribution source and `tests.mcp_integration.test_cli_capture` tests. |
| Native steering | On CPython 3.13, install `.[steering]` and run `experiments/codex_steering/platform_fixture.py` with the installed entry point and the checksum-verified, pinned Apple silicon Codex release asset. The fixture uses a synthetic provider. |
| Wheel and sdist | On CPython 3.14, use the pinned build requirements, verify archive contents and install each artifact in a fresh environment. Check the import location, CLI version and help, and run `pip check`. |
| MCP | On Python 3.10, 3.13 and 3.14, run all four SDK profiles below. Use a separate opposite-major client via `SESSION_PEER_MCP_CLIENT_PYTHON` and set `SESSION_PEER_MCP_REQUIRE_CLIENT=1`. Keep resolved package lists and audit both environments. |
| Relay | Run the Relay suite on Python 3.11, 3.13 and 3.14 with the Relay extra installed. |
| Control | For Node 22, 24 and 26, run `npm ci --engine-strict`, type checks, build/tests and the production dependency audit in `control/`. Run the Node/Python integration suite with `SESSION_PEER_CONTROL_INTEGRATION=1` after each build. |

The [previous hosted macOS configuration](https://github.com/abruption/session-peer/blob/1dad1f23b9b7cf1b8e43403c4e5bebbc91c3cd21/.github/workflows/ci.yml)
records the original fixture and audit commands, including the native steering
download and checksum. Use the pin required by the candidate version of the
fixture.

## MCP SDK profiles

At the 2026-11-09 preparation checkpoint, the v1.5.0 source candidate's MCP CI
was configured for Python 3.10/3.13/3.14 on macOS/Linux with four SDK profiles,
for 24 cells:

| Profile | SDK constraint | Constraint file |
| --- | --- | --- |
| `minimum` | `mcp==1.30.0` | `.github/requirements/mcp-minimum.txt` |
| `latest1` | `mcp>=1.30,<2` | `.github/requirements/mcp-latest1.txt` |
| `minimum2` | `mcp==2.3.0` | `.github/requirements/mcp-minimum2.txt` |
| `latest2` | `mcp>=2.3,<3` | `.github/requirements/mcp-latest2.txt` |

Each profile retains resolved versions and audits its runtime graph (including
pip/setuptools bootstrap packages) separately from pinned build/audit tooling.
Transitive dependencies resolve normally, not at their individual minima.
SDK/protocol fixtures exercise real stdio clients, isolated opposite-major
clients in both directions using `2025-11-25`, and SDK 2 negotiation using
`2026-07-28`. They check camelCase wire aliases and the unchanged six-tool/project
result contract without asserting byte-identical SDK framework output across
protocol versions. The configured matrix does not prove current success; inspect
the exact-head run and reports. Existing latest-resolution and release audits
remain required. At that preparation checkpoint, published v1.4.2 used SDK 1;
ordinary package installation or upgrade did not deliver the candidate.

Python floors remain core 3.9, MCP 3.10 and Relay 3.11. Fixture and package checks
do not establish live native-agent, SSH, Windows 3.14 or free-threaded Python
acceptance.

After building exactly one wheel and one sdist, validate the full distribution
contract with:

```bash
SESSION_PEER_DIST_DIR=dist \
  python -m unittest discover -s tests/distribution -t . -v
```

The distribution contract compares complete archive contents, not a sentinel
subset, and rejects legacy compatibility code, tests, prototypes, operational
state, credentials, private keys, and local databases.
