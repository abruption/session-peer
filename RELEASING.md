# Releasing session-peer

## v1.8.1 preparation

The [candidate notes](docs/releases/v1.8.1.md) cover security maintenance. Verify the candidate tree, protected-main checks and local macOS evidence before signed release preparation.

## v1.8.0 preparation

The [candidate notes](docs/releases/v1.8.0.md) cover paired-receiver discovery, messaging and handoff fixes, and CI maintenance. Verify the exact protected main commit and local macOS results before building signed assets.

## v1.7.3 preparation

The [candidate notes](docs/releases/v1.7.3.md) cover Control reliability and dependency updates, the Python WebSocket dependency floor, and the Control reference runtime. Build signed artifacts from the verified release commit after the preparation PR is merged.

## v1.7.2 preparation

The [candidate notes](docs/releases/v1.7.2.md) cover MCP capture and discovery bounds, Claude skill diagnostics, and Control device-list recovery. Build signed artifacts from the verified release commit after the preparation PR is merged.

## v1.7.1 preparation

The [candidate notes](docs/releases/v1.7.1.md) cover Control dependency updates and Node 26 support. Prepare signed assets from the verified `main` commit after the preparation PR is merged.

## v1.7.0 preparation

The [candidate notes](docs/releases/v1.7.0.md) cover opt-in local Codex steering and PR workflow maintenance. Prepare the release artifacts from the verified `main` commit after the preparation PR is merged.

## v1.6.3 preparation

The [candidate notes](docs/releases/v1.6.3.md) describe the Windows Claude reply fixes, Control dependency updates, and hosted Relay retirement documentation. Prepare release artifacts from the verified main commit after the preparation PR is merged.

## v1.6.2 preparation

2026-11-19. The v1.6.2 source candidate includes Vite 8.3.8 from #407 (GHSA-p4f5-76q4-ffq7) and better-sqlite3 12.8.0, which bundles the SQLite 3.51.3 WAL-reset fix. Control deployments build from verified source and its lockfile. Verify the Python wheel and sdist separately.

## Publication record — v1.6.1 (verified 2026-11-17)

[GitHub v1.6.1](https://github.com/abruption/session-peer/releases/tag/v1.6.1) was published as stable/Latest and immutable at `2026-11-17T03:19:08Z`, from source `23ec62bf0f25cbf1cdbf6ea04710d0854ad34e80`. Its lightweight tag points directly to that commit. PyPI uploaded the non-yanked wheel at `2026-11-17T03:21:20.924302Z` and sdist at `2026-11-17T03:21:22.395012Z`; actual downloads match the locked assets. The [publication record](docs/releases/v1.6.1.md#v161-publication-record) includes exact hashes and the separate GitHub installer asset, which is not a third PyPI file.

All 49 [main CI](https://github.com/abruption/session-peer/actions/runs/44007602649), 3 [CodeQL](https://github.com/abruption/session-peer/actions/runs/44007603025), 5 [preparation](https://github.com/abruption/session-peer/actions/runs/44008951082) and 6 [publication](https://github.com/abruption/session-peer/actions/runs/44009347500) jobs passed. All 7 asset hashes, provenance and authenticated attestations were verified; postverification independently installed wheel/sdist in fresh environments. Required human PyPI approval was confirmed; this task did not automate approval or bypass protections. The API exposes no exact approval timestamp, and the exact UTC of the pending observation was not separately recorded. Preserve all records below byte-for-byte. Publication does not repair existing installations or imply global/service/Control/skill rollout or new native/SSH/ACK acceptance.

## v1.6.1 preparation

Prepared on 2026-11-17 against published v1.6.0. At this checkpoint v1.6.1 is an unpublished source candidate. Integrated base: `0154c33f14dc5b9a64c4a3937c2eb50901ed28a4`, before version preparation, not the final release commit. The [preparation notes](docs/releases/v1.6.1.md) cover #401 embedded installer verifier startup isolation and #403's Ubuntu/Python 3.9 runner pin. Other Python/SDK floors, runtime contracts and independent skill v0.5.1/minimum 0.9.1/full 1.4.0 remain unchanged. This does not repair installed runtimes or old immutable assets, establish actual exploitation, or add native/SSH/ACK qualification. #367 is excluded.

The owner has authorized preparation, normal review/merge, tagging and publication. Require independent review, exact preparation-head and final protected-main checks, reproducible artifacts, current audits and fresh wheel/sdist installs. Verify all 7 frozen assets including `SHA256SUMS` and `release-provenance.json`, exact tag/source and authenticated attestations; required human PyPI environment approval remains mandatory even when private login/binding rechecks are omitted. Do not bypass protections or announce availability before verification. Global installs, receivers, MCP server restarts, Node Control and skill rollout remain separate.

Preserve every record below byte-for-byte. Add actual GitHub/PyPI publication evidence separately; never rebuild or replace old tags/assets for wording changes.

## Publication record — v1.6.0 (verified 2026-11-15)

[GitHub v1.6.0](https://github.com/abruption/session-peer/releases/tag/v1.6.0) was published as stable/Latest and immutable at `2026-11-15T05:34:06Z`. Its lightweight tag points directly to source `8a45803748baf371dd31bb33db5db68373cd45f5`; it is not an annotated tag. PyPI uploaded the non-yanked wheel at `2026-11-15T05:36:12.216330Z` and sdist at `2026-11-15T05:36:13.738944Z`. Actual downloads match the locked assets; exact hashes and tag details are in the [publication record](docs/releases/v1.6.0.md#v160-publication-record).

All 49 [main CI](https://github.com/abruption/session-peer/actions/runs/43680720785), 3 [CodeQL](https://github.com/abruption/session-peer/actions/runs/43680720818), 5 [preparation](https://github.com/abruption/session-peer/actions/runs/43681446312) and 6 [publication](https://github.com/abruption/session-peer/actions/runs/43681634997) jobs passed. All 7 asset hashes, provenance and authenticated attestations were verified, and wheel/sdist postverification used separate fresh installation environments. Required human `pypi` approval by `abruption` was observed; the API exposes no exact approval timestamp. No administrator bypass or protection change occurred. Preserve every preparation record below unchanged. Publication does not establish global/fleet/service/Control/skill rollout or broader native/platform/ACK support.

## v1.6.0 preparation

Prepared on 2026-11-15 against published v1.5.0. At this checkpoint v1.6.0 was an unpublished source candidate, not a publication announcement. Integrated base: `0c5bd4243d76ac951dd70bca2b56c8a103fa4231`, before version preparation, not the final release commit. The [preparation notes](docs/releases/v1.6.0.md) cover #393/#396 bounded MCP pages and #394/#395 Claude permission-error reporting. There are seven MCP tools; existing policy/host approvals, native submission/consumption/ACK distinctions and Python/SDK floors remain. #367 and dependency/research work are excluded.

The prospective `SKILL.md` asset remains independently published v0.5.1, minimum 0.9.1/full documented coverage 1.4.0 and receiver `codexBin` floor 1.0.1, with the existing exact source/hash outside wheel/sdist. No Control, service, fleet or skill rollout is included.

Only release-PR preparation is requested. Require independent review, exact preparation-head and final protected-main checks, reproducible builds, current audits and fresh installations. Tag/draft creation, workflow dispatch, publication and operations are later separately authorized gates; publication must verify 7 frozen assets including `SHA256SUMS` and `release-provenance.json`, authenticated attestations and required human PyPI environment approval. Preserve every dated record below byte-for-byte and add actual publication evidence separately; never replace old immutable assets.

## Publication record — v1.5.0 (verified 2026-11-09)

[GitHub v1.5.0](https://github.com/abruption/session-peer/releases/tag/v1.5.0) was published as stable/Latest and immutable at `2026-11-09T11:53:51Z`, from source `9a0b23ff5e1f83e1cee4dc22bec7e3c0ca8063bb`. PyPI uploaded the wheel at `2026-11-09T11:56:07.458092Z` and sdist at `2026-11-09T11:56:09.127893Z`; both are non-yanked and match locked asset hashes. The [publication record](docs/releases/v1.5.0.md#v150-publication-record) retains exact hashes, tag-object details and evidence links.

[Main CI](https://github.com/abruption/session-peer/actions/runs/42609705390), [preparation](https://github.com/abruption/session-peer/actions/runs/42612126606) and [publication](https://github.com/abruption/session-peer/actions/runs/42612614015) succeeded for that source, including authenticated assets and independent package-install verification. Required human `pypi` approval by `abruption` was observed; the review response does not expose an exact approval timestamp. Preserve every preparation section below as dated history. No tag/assets were replaced; no service, fleet, Control or skill rollout or new native/SSH/ACK qualification is implied.

## v1.5.0 preparation

Prepared on 2026-11-09 against published v1.4.2. At that preparation checkpoint this was an unpublished source candidate, not a publication announcement. Integrated source base: `a622dc0d9f04a252af65147eb36188998bf0c8b4`, before version preparation, not the final publication commit. The [candidate notes](docs/releases/v1.5.0.md) cover #390 SDK 1/2 compatibility, dependency maintenance #386/#383/#385/#382, #379's test-only Paramiko 5.1.0/assertion update, and #381's Control dependencies and checks. The six tools, result/policy/permission/ACK boundaries and Python floors remain; no new real OAuth, production-database, native/SSH/Windows acceptance is asserted. #387/#388 and research drafts are separate.

The prospective `SKILL.md` asset remains skill v0.5.1/minimum 0.9.1/full documented coverage 1.4.0, receiver `codexBin` floor 1.0.1, with its existing exact source/hash. It remains outside wheel/sdist. Control is private version 0.1.0 and is not included in the Python packages; service deployment and independent skill installation remain separate.

The owner requested a preparation PR only. No merge, tag/draft creation, workflow dispatch, publication, global install or operational rollout is performed. Require current-head review/checks and final protected-main CI. Later separately authorized publication must verify all 7 frozen assets (including `SHA256SUMS` and `release-provenance.json`), authenticated attestations, exact tag/source, current audits, fresh independent wheel/sdist installs and mandatory human PyPI environment approval. These are remaining gates, not completed results here. Preserve historical SDK 1 security/CI records and immutable assets; record actual publication separately without replacing old assets.

## Publication record — v1.4.2 (verified 2026-11-05)

[GitHub v1.4.2](https://github.com/abruption/session-peer/releases/tag/v1.4.2) was published as stable/Latest and immutable at `2026-11-05T09:45:30Z`, from `27b088735f065b6785dc6f3892cf132926657bdf`. PyPI uploaded the wheel at `2026-11-05T09:47:52.170326Z` and sdist at `2026-11-05T09:47:54.295391Z`; both are non-yanked and match the locked asset hashes. The [publication record](docs/releases/v1.4.2.md#v142-publication-record) contains the exact filenames, hashes and verification boundaries.

The [preparation workflow](https://github.com/abruption/session-peer/actions/runs/42004210137) and [publication workflow](https://github.com/abruption/session-peer/actions/runs/42005013865) succeeded for that source, including asset/provenance authentication, fresh dependency audits and independent wheel/sdist installation checks. Required human `pypi` approval by `abruption` was observed in the review history; the response exposes no exact approval timestamp. Preserve the dated preparation sections below and the immutable assets. Publication does not establish fleet rollout, service restarts, independent skill updates or new native/SSH/ACK/platform acceptance.

## v1.4.2 preparation

Prepared on 2026-11-05 against published v1.4.1 ([GitHub](https://github.com/abruption/session-peer/releases/tag/v1.4.1), [PyPI](https://pypi.org/project/session-peer/1.4.1/)). At this dated checkpoint, v1.4.2 is an unpublished maintenance candidate. Integrated maintenance base: `c265861d5251f8bab65229521444168e23bc13a9`, before version preparation, not the final release commit. The [maintenance notes](docs/releases/v1.4.2.md) cover PR #372 / #370 test/CI time bounds and PR #374 / #373 localized operator terminology and documentation checks. Runtime behavior changes only in the version value; neither the original CI stall cause nor a runtime defect fix is claimed. #316 monitoring, #367 aggregate discovery and Long-term work remain separate.

The prospective `SKILL.md` support asset remains skill v0.5.1, minimum 0.9.1/full 1.4.0 and receiver `codexBin` floor 1.0.1, outside wheel/sdist; exact source/hash details are in the maintenance notes. This patch does not publish a new skill, update independently managed installations, restart receivers or deploy Node Control.

The owner requested preparation, not merge, tag/draft creation, workflow dispatch, publication or operations. Require current-head review/checks and final protected-main CI. Any later authorized publication must verify all 7 frozen assets (including `SHA256SUMS` and `release-provenance.json`) and authenticated attestations against the exact tag/source, run current dependency audits and fresh wheel/sdist installation checks, and retain required human PyPI environment approval. These gates are pending, not results asserted here; omitting a private login/binding recheck does not waive human approval or repository protections. Preserve old tags/assets and dated records, and record actual publication separately. No new native/SSH/ACK/platform qualification is included.

## v1.4.1 preparation

Prepared on 2026-11-03 against published v1.4.0. At this dated checkpoint, v1.4.1 is an unpublished maintenance candidate. Integrated maintenance base: `192b77ec4a168859c26fe886ff42901f24060608`, before version preparation, not the final release commit. The [maintenance notes](docs/releases/v1.4.1.md) cover the independently published skill v0.5.1 compatibility copy and publication guidance from PR #366 / #369. They claim no runtime defect fix or #370 test repair; #367 and Long-term work remain separate.

The prospective `SKILL.md` support asset uses skill v0.5.1, source `95cf5e1dd92654775b2f0ea86c1cb4b6107f49c3`, 31688 UTF-8 bytes, SHA-256 `922512869577cc3d8b9d305641479e2dd659f0e669298584ca06f1ca15de1d31`, minimum 0.9.1/full 1.4.0 and receiver `codexBin` floor 1.0.1, outside wheel/sdist. The skill release API reports `immutable=false`; exact source/hash pinning is not GitHub-enforced immutability. The immutable runtime v1.4.0 skill asset remains v0.4.1.

The owner has authorized normal merge, tagging and publication, not protection bypasses. Require current-head review/checks, final protected-main CI, all 7 frozen assets, `SHA256SUMS`, `release-provenance.json`, authenticated attestations, dependency audits, fresh wheel/sdist installation checks and the required human PyPI environment approval. These gates are not asserted complete here; skipping the private login/binding recheck does not waive human approval. Preserve old tags/assets and history; record actual publication separately. No new native/SSH/ACK/platform qualification, global install or operational rollout is included.

## Publication record — v1.4.0 (verified 2026-11-03)

Runtime v1.4.0 was published from `476c67e636ef02cb93797dd2f42252dfe577625f` on GitHub at `2026-11-02T04:36:59Z`; PyPI uploaded the wheel and sdist at `2026-11-02T04:38:34.686393Z` and `2026-11-02T04:38:36.363777Z`. The [publication record](docs/releases/v1.4.0.md#v140-publication-record) links exact hashes and successful preparation/publication evidence. The runtime's immutable skill asset remains v0.4.1; subsequent repository snapshot synchronization to the separately published skill v0.5.1 does not replace it or update installed skills. Keep the dated preparation sections below as history; publication does not establish operational rollout or new native/ACK acceptance.

## v1.4.0 preparation

Prepared on 2026-11-02 against published v1.3.3. At this dated checkpoint, v1.4.0 is an unpublished candidate. Integrated source base: `f290973962c63548f24153eeee12a8e3666fd043`, before version preparation, not the final release commit. The [release notes](docs/releases/v1.4.0.md) cover #356–#359 / #361–#364: bounded MCP discovery, delivery preflight and diagnostics, and approved route presets. Integrated-base [CI](https://github.com/abruption/session-peer/actions/runs/41381070618) passed 37 jobs and [CodeQL](https://github.com/abruption/session-peer/actions/runs/41381070309) passed at the same base; neither replaces final preparation-head or protected-main checks.

The existing compatibility snapshot and prospective `SKILL.md` support asset remain published skill v0.4.1, source `263b0c333d539dc4e885b16ae3369a26f33097d8`, 27126 UTF-8 bytes, SHA-256 `fdf5697c04f4a37194986622afb3a7966bb02631c128cf18a323e3fbe5ae90ed`, minimum 0.9.1/full 1.3.2 and receiver `codexBin` floor 1.0.1, outside wheel/sdist. Proposed skill 0.5.0/minimum 0.9.1/full 1.4.0 requires actual runtime publication and separate approval, then an exact tag/source/hash snapshot PR. A missing future skill tag does not block runtime preparation; do not relabel changed bytes as 0.4.1 or update installed skills here.

This preparation authorizes no merge, tag/draft creation, workflow dispatch, publication or operations. Review the exact current head and require current-head checks and final protected-main CI. Separately authorized publication must verify all 7 frozen assets, including `SHA256SUMS` and `release-provenance.json`, against exact tag/source and authenticated attestations, run audits and fresh installation checks, and retain required human PyPI environment approval even when the private login/binding recheck is skipped. Preserve all v1.3.3 records and the historical runbook below unchanged; freeze publication-neutral dated notes and add actual publication evidence separately before the [post-publication documentation check](#post-publication-documentation-check). No new live Native/SSH, Windows 3.14 or free-threaded acceptance, ACK/deduplication/handoff guarantees, owning app-server support or support promotion is claimed; unknown roles/outcomes, queued-not-ACK and no automatic retry remain. Python publication, global MCP environments, services, Node Control and independent skills require separate operational authorization.

## v1.3.3 preparation

Prepared on 2026-10-30 against published v1.3.2. At that preparation checkpoint, v1.3.3 was an unpublished candidate. Integrated source base: `ec2f7fc808f1e22519348091d51c28a2fd522caf`, before version preparation, not the final release commit. The [maintenance notes](docs/releases/v1.3.3.md) cover #349/#352 PR guidance and warning-only references, #350/#353 standard CPython 3.14 fixture/package CI, #351/#354 post-publication documentation, and the compatibility snapshot of published Python skill v0.4.1. The prospective `SKILL.md` support asset uses commit `263b0c333d539dc4e885b16ae3369a26f33097d8` in `abruption/session-peer-skill` at tag `v0.4.1`, SHA-256 `fdf5697c04f4a37194986622afb3a7966bb02631c128cf18a323e3fbe5ae90ed`, minimum 0.9.1/full 1.3.2 and receiver `codexBin` floor 1.0.1; it is outside wheel/sdist and independent of runtime 1.3.3.

Integrated-base [CI](https://github.com/abruption/session-peer/actions/runs/40982760413) and [CodeQL](https://github.com/abruption/session-peer/actions/runs/40982759604) succeeded for the source base above. These results do not replace checks of the preparation head or final protected-main source. The 10 new 3.14 cells passed in the [initial CI](https://github.com/abruption/session-peer/actions/runs/40880779432) before the classifier was added, and the [updated full CI](https://github.com/abruption/session-peer/actions/runs/40882642483) passed after that addition. Core POSIX cells cover 3.9/3.13/3.14, while Windows remains at 3.13.

Preparation does not authorize merge, tag creation or publication. Require normal review, successful current-head checks and final protected-main CI; a separately authorized publication must verify all 7 frozen assets, including `SHA256SUMS` and `release-provenance.json`, with exact tag/source, authenticated attestations, dependency audits and fresh installations, and retain required human PyPI environment approval. Skipping a private PyPI login/binding recheck does not waive that approval. Do not announce publication in advance or reuse old tags/assets. Keep the v1.3.2 records below unchanged and follow the [post-publication documentation check](#post-publication-documentation-check) only after actual GitHub and PyPI evidence exists. No new native/Windows 3.14/free-threaded acceptance, runtime authentication/protocol/ACK behavior, service rollout, global install or independent skill release is included.

## Publication record — v1.3.2 (verified 2026-10-29)

On 2026-10-29, a read-only recheck verified the [GitHub v1.3.2 release](https://github.com/abruption/session-peer/releases/tag/v1.3.2) as published, stable and immutable at 2026-10-28T01:52:40Z, from `f5e7c49554ff02771990a151e00b52f2abf3df0a`. The separately checked [PyPI version record](https://pypi.org/pypi/session-peer/1.3.2/json) has the wheel and sdist uploaded at 2026-10-28T01:55:11.612762Z and 2026-10-28T01:55:13.659910Z, both non-yanked. Exact file hashes and evidence are in the [maintenance publication record](docs/releases/v1.3.2.md#v132-publication-record).

The preparation sections below preserve historical checkpoints, not the current publication status or instructions to reuse old tags. Python publication, Node Control deployment, receiver environment updates/restarts and independently managed skill updates are separate.

<a id="post-publication-documentation-check"></a>

## Post-publication documentation check for future releases

1. Verify the exact GitHub tag/commit, release status and publication time; independently verify the PyPI file set, non-yanked status and hashes against the locked, attested candidates. A GitHub release alone does not prove PyPI availability.
2. Add a separate dated publication record with source commit, UTC timestamps, evidence links and artifact hashes. Preserve the dated preparation snapshot instead of rewriting it as completed acceptance.
3. Refresh current installation/status guidance in all four README editions and current version-specific guides. Prefer release/PyPI links for version-neutral availability guidance; preserve historical version references.
4. Run documentation/i18n, link/anchor, generator and release-consistency checks, then use a normal documentation PR. Do not announce publication in advance, rebuild or replace published tags/assets for wording changes, or imply automatic service/skill deployment.

## v1.3.2 preparation

Gate-fix source base after PR #345: `a68c6cf16c234cd3fe72926e519e4178c093081a`. Integrated preparation base after merged PR #347: `ef7748a78e6b466f67074708f5c14decf37f31d7`, before the version-preparation commit. Final publication evidence identifies the release commit separately.

Prepared on 2026-10-28 against published v1.3.1. The [maintenance notes](docs/releases/v1.3.2.md) cover #341/#342 Direct startup/accept/TLS diagnostics, the older-Python experimental probe fix and macOS firewall guidance. Direct-feature source base: `dac1c30b1553136b9379be0c6d94eef34ccbad51`, not the final integrated release commit. Original-runtime pairing recovered after the owner's Python.app firewall approval; the Direct diagnostic change does not automate that permission or change Direct transport/authentication/retry behavior. Require current preparation review, protected-main CI, audits, reproducible artifacts and fresh installs. Wait for successful preparation/attachment and verify all 7 immutable assets, SHA256SUMS, release-provenance.json and authenticated attestations against the exact tag/source before publication; required human PyPI environment approval remains. Publication does not deploy services or update independently managed skills. Preserve the historical procedures below without reusing their tags. Optional receiver diagnostics require the receiver's own package/environment update and explicit process restart; updating only standalone session_peer.py is insufficient.

PR #345 has merged separately reviewed commits for #343's Better Auth/core 1.7.7 security update and #344's protected-read SIGINT fixture synchronization; PR #347's MCP floor/CI-profile change is also merged. The reviewed PR #347 head passed all 32 checks, including the 8 MCP cells, and automatic Codex code/security reviews separately completed without findings. Require successful current-main checks before the release-preparation PR merge; local or PR validation does not replace them. Node Control is outside Python wheel/sdist and needs a separately authorized service rollout. Review upstream OAuth verification-prefix changes and coordinate upgrades across servers sharing verification storage; pending OAuth sign-ins may need to be started again. This preparation performs no operational rollout, session revocation or data migration. The fixture repair changes no product signal behavior, and passing reruns do not prove the cause of historical CI failures.

The #346/#347 MCP change requires `mcp>=1.30,<2`, with exact SDK floor `1.30.0` and latest compatible `1.x` profiles. Core Python 3.9 and the MCP Python 3.10+ marker are unchanged. POSIX CI defines 8 Mac/Linux × Python 3.10/3.13 × SDK-profile cells; transitive dependencies resolve normally rather than all being pinned to their minima. Actual installed `stdio` contracts are tested, not HTTP/OAuth exploitability. Local Mac checks passed 28 MCP tests in each of 4 profiles, audits reported 0 vulnerabilities and documentation passed 69 tests; require final CI separately.

## v1.3.1 preparation

Prepared on 2026-10-27 against published v1.3.0. The [maintenance notes](docs/releases/v1.3.1.md) cover the Node Control Zod fix (#338/#339), published compatibility skill v0.4.0 (#334/#335), and download badges (#336/#337). Merge the dependency fix before this preparation. Require current review and protected-main CI, then verified immutable artifacts and required human PyPI environment approval. Python publication does not update a running Control service or independently managed skills. Historical release procedures below must not reuse old tags.

## v1.3.0 preparation

Prepared on 2026-10-23 against published 1.2.1. The [release notes](docs/releases/v1.3.0.md) describe the six merged feature PRs and remaining boundaries. Integrated source base: `a0e7af032fd372334782cc3ac3d97b21c71dd797`, before the version-preparation commit. Its CI and CodeQL passed; final preparation review, exact protected-main CI, dependency audits, generated standalone and package/install checks remain required. Skill and plugin versions remain independent.

The owner authorized version preparation, tagging and publication; that authorization does not waive repository protections or the required human PyPI environment approval. Freeze publication-neutral notes before building. After preparation workflow dispatch, wait for attach-draft success and verify all seven immutable assets (including SHA256SUMS and release-provenance.json) and authenticated attestations against the exact tag and commit. Record actual publication evidence separately. Local builds are rehearsal evidence; package publication does not deploy services or update installed devices. The sections below preserve historical procedures and do not instruct reuse of old tags.

Version 1.1.0 is published. GitHub published v1.1.0 on 2026-10-09 at 06:46:41 UTC, from commit 8ca77cf31254c8287a2593fe484bb30a7dba2727; PyPI published the wheel and sdist at 08:04:35 and 08:04:37 UTC. See the [GitHub release](https://github.com/abruption/session-peer/releases/tag/v1.1.0) and [PyPI version record](https://pypi.org/pypi/session-peer/1.1.0/json). Publication is not operational deployment or completion of every experimental handoff gate.

The sections from source/configuration gates through publication recovery below preserve the historical 2026-10-09 release procedure, not a request to run it again. Do not recreate, move or reuse v1.1.0 or rerun its publication examples. For a future version, use a new reviewed version and repeat the gates with fresh evidence and explicit authorization. Preparation, immutable GitHub publication, required human PyPI environment review and operational deployment remain separate. Protected main requires reviewed, up-to-date PRs and the aggregate release gate, including Python platform matrices, documentation, shell, package/standalone/MCP/Relay/Control tests, integrations and Python/Node dependency audits.

## Published v1.1.2 — historical preparation

GitHub published v1.1.2 on 2026-10-13 at 06:39:11 UTC from f3993bf8988dd301b7e14402e63e8ac04e5e2300. The earlier unpublished-candidate wording is historical. Never recreate, move or reuse v1.1.2; the v1.1.0 commands below are historical examples only.

```bash
# Historical v1.1.2 example: do not rerun or reuse this version.
git fetch origin main --tags
release_tag=v1.1.2
release_commit=$(git rev-parse origin/main)
git tag "$release_tag" "$release_commit"
git push origin "$release_tag"
gh release create "$release_tag" --repo abruption/session-peer \
  --target "$release_commit" --title "session-peer $release_tag" \
  --notes-file "docs/releases/$release_tag.md" --draft --latest
gh workflow run prepare-release.yml --repo abruption/session-peer \
  --ref main -f tag="$release_tag"
```

STOP after dispatch: `gh workflow run` returns before preparation finishes. Identify the run for v1.1.2 at the exact release commit and wait with `gh run watch <prepare-run-id> --repo abruption/session-peer --exit-status`. Do not execute the publication block unless that run succeeds, including `attach-draft`. Keep the release a draft while reviewing exactly seven attached assets, SHA256SUMS, release-provenance.json and their authenticated attestations against the tag and commit. Failure, missing assets or unverified evidence means stop without publishing. Only after this separate verification may the following publication command be executed.

```bash
# Historical v1.1.2 example: do not rerun or reuse this version.
gh release edit v1.1.2 --repo abruption/session-peer \
  --draft=false --prerelease=false --latest
```

## v1.2.1 preparation — no publication authorization

Prepared on 2026-10-19 against published 1.2.0. The [candidate notes](docs/releases/v1.2.1.md) record PR #319/#317 (bounded macOS Orca Claude inventory), #320/#318 (bounded skill frontmatter) and #303/#302 (canonical compatibility skill 0.3.3). Integrated source base: `32e76d2c85d945d66466f630d9729ec0be5288d8`, not the final preparation or publication commit. Plugin and skill versions remain independent of Python 1.2.1; no global installation or operational deployment is included. Preparation PR #321 also includes the #322 handled-signal staging-ownership fix. Controlled local reproduction is separate from the unproven original CI cause; SIGKILL, host loss and arbitrary interruption of cleanup are not covered, and unknown never grants automatic retry.

The three scoped PRs are merged; complete final-head validation, independent review, package installation checks and current dependency audits. Require successful CI on the exact protected main after a separately authorized preparation-PR merge. The 2026-10-19 unused-tag/PyPI checks are dated observations, not a version reservation. No current private Trusted Publisher verification is claimed; the required human pypi environment approval remains mandatory. #316 and the remaining native/handoff acceptance gates remain separate and unclosed by this preparation.

This section supplies no executable release commands and authorizes no merge, tag/draft creation, workflow dispatch, publication or deployment. After separate authorization, recheck all gates, stop after dispatch until attach-draft succeeds, and review all seven immutable assets, SHA256SUMS, release-provenance.json and authenticated attestations against the exact tag/commit. Local preparation builds are not publishable release assets; do not announce publication or replace immutable assets to update metadata.

## v1.2.0 — published record and historical preparation

GitHub published stable, immutable v1.2.0 on 2026-10-16 at 12:39:13 UTC from `4fc526f36afc65bb6ec460439eb0986c09ecc8ee`; PyPI uploaded the wheel at 12:41:38.903354 UTC and sdist at 12:41:40.537212 UTC. The 2026-10-19 read-only recheck confirmed the [GitHub release](https://github.com/abruption/session-peer/releases/tag/v1.2.0) and [PyPI record](https://pypi.org/pypi/session-peer/1.2.0/json). The candidate wording below, including unpublished and PR #315 remaining open, preserves the 2026-10-15/16 preparation snapshot, not current status or instructions. Never reuse v1.2.0 or modify its immutable assets.

Prepared on 2026-10-15 against published 1.1.2. The milestone target is 2026-10-18, not a publication promise. PR #305, #311, #310, #308, #313 and #314 are now merged in that order; their exact merge commits are recorded in the [candidate notes](docs/releases/v1.2.0.md). This version/docs-only preparation incorporates those changes from main. Issues #180, #181, #268, #304, #306 and #307 remain open.

Updated on 2026-10-16 against integrated source base `21a0be0c0c5bcb8bca214d90a873b7479d7ba97a`. PR #315 remains open for final-head local validation, CI and review. This source base is not the final release-preparation or publication commit, and v1.2.0 remains unpublished.

The #311 macOS discovery policy remains metadata-only: standalone list never executes Codex or queries its version, and conservatively checks ordinary as well as forced preferences. This may refuse newer environments whose native loader ignores ordinary values. Send/dry-run uses bounded native-version evidence: only the exact reviewed 0.162.1 selects forced-only checks; older, unavailable or unreviewed evidence includes ordinary values. Physical child cwd and consumer alias checks reduce known configuration ambiguity, not startup-storage or atomic identity uncertainty.

The send/dry-run version probe has a 3-second timeout and a separate cleanup allowance of up to 2 seconds; it is not part of metadata-only list.

The unexplained Relay exit139 and separate local transport-creation and shutdown diagnostics remain monitored in #316. Passing reruns do not establish a cause, relationship or fix. No test, audit or protection is bypassed.

Before merging PR #315 or publication, review its final head, check standalone regeneration and document hashes, and rerun complete tests, package installations and current dependency audits. Require green CI on the exact main commit after the separately authorized preparation-PR merge. Recheck unused v1.2.0/PyPI 1.2.0 and immutable-release/tag rules. The owner omitted the current private Trusted Publisher binding recheck; it is not recorded as verified. Explicit authorization is still required for merging PR #315, tag creation, draft creation, workflow dispatch and publication; the required human pypi environment review is not waived. After authorized preparation, stop after dispatch until attach-draft succeeds and all seven assets (including SHA256SUMS and release-provenance.json) and their attestations match the exact commit. No release commands are supplied for execution by this preparation. Operational deployment remains separate.

Merge the release-preparation PR last, after all six scoped PRs. Update and review its final head against merged main; historical approvals do not authorize v1.2.0. Prep-only CI and local integration artifacts are rehearsal evidence, not publishable release assets. Before the final release build, freeze all four README status notices in publication-neutral wording. After final protected-main CI succeeds, rebuild and verify release assets through the authorized preparation workflow at that exact main commit, then review all seven immutable assets (including SHA256SUMS and release-provenance.json) and their attestations before publication. At publication time, add a separate documentation record from actual publication evidence; never rebuild or replace immutable assets to change their frozen metadata, and do not announce publication in advance.


## Historical evidence and current boundaries

The five-host v1.0.0 RC4 rc4-rerun-02 campaign ran for 14,436.65 seconds: complete record, public health 241/241, probes 147/147, submissions 21/21 and Relay restart recovery in 3.182 seconds. Independent ACKs were 20/21. T120 Windows native Claude had no confirmed original ACK because its TUI closed; a distinct one-shot check later received an exact ACK. The owner accepted this exception in #164. Keep 20/21 unchanged; this historical evidence does not validate v1.0.4 or v1.1.0. #161 remains open with the external stall root cause unconfirmed.

Historical snapshot on 2026-10-09: The published Python/PyPI version is 1.1.0; its tag and GitHub release are v1.1.0. The plugin version remains independent. Core requires Python 3.9+, MCP 3.10+, Relay receiver/server Unix or WSL and Python 3.11+. Service receivers need Codex on their service PATH or an operator-owned codexBin binding. Package publication does not establish hosted remediation, fleet installation, production restarts, live OAuth health or agent ACKs. Unknown outcomes never authorize automatic resend.

## Source and configuration gates

1. Review the v1.1.0 candidate against published 1.0.4 and all four release notes. PR #261 and feature PRs #283–#290 are merged through normal protections at integrated base `3b328799b73b69e3640534ce229ec5ba565ca894`. Require exact preparation-head and final integrated-main checks; preserve both parser protections and frozen contract bytes, and reassess #180/#181/#268 unsupported gates and companion skill PR #30. Preserve published v1.0.3 security history and skill 0.3.2/minimum 0.9.1/full 1.0.1. Check package/generated versions, four README published/candidate distinctions and archives; keep legacy cc_peer.py frozen and excluded. Exclude credentials, keys, databases, replay state, browser profiles, local evidence and chats.
2. Run the complete local suite and PR release gate. Require successful CI on exact integrated public main after merge; private advisory fork checks are not a substitute for that public release gate. Validate clean wheel/sdist installs, isolated installed imports, exact CLI version, initialized-home JSON list, extras and pip check. An explicitly selected Codex home with no state database must fail closed with state_db_missing; this does not describe every empty discovery result. Do not submit live messages for this gate.
3. Verify PyPI has no 1.1.0 files. The 2026-10-07 preparation check returned HTTP 404 for the historical 1.0.4 version JSON. Verify GitHub Immutable Releases and the v* tag ruleset: creation allowed, tag update/deletion blocked with no bypass. The owner enabled these on 2026-10-03 (ruleset 24408525); the 2026-10-05 check confirmed the strict main release gate. The 2026-10-07 GitHub API check reconfirmed Immutable Releases enabled and ruleset 24408525 active, covering refs/tags/v* with update/deletion blocked and no bypass. Historical v1.0.2 was nonimmutable with no assets and is not a verified standalone release; recheck current settings before publication.
4. Verify the Trusted Publisher maps session-peer to abruption/session-peer, publish.yml and pypi. A signed-in PyPI browser inspection on 2026-10-05 verified that mapping; it is historical evidence, not a new PyPI browser verification. The 2026-10-07 GitHub API check reconfirmed required reviewer `abruption`, self-review allowed (`prevent_self_review: false`) and `v*` tags accepted. Administrator bypass was enabled at the 2026-10-05 check (`can_admins_bypass: true`); do not treat that historical observation as a new bypass-policy check. The owner's earlier [2026-09-29 mapping check](https://github.com/abruption/session-peer/issues/235#issuecomment-5882178667) is historical evidence too. Recheck settings, use normal human review and never silently bypass it.

## Prepare the immutable draft

After the preparation PR is merged, record the exact main commit and create a lightweight tag at it. Never move an existing tag. Run preparation as the repository owner on protected main at that exact commit; a main advance between dispatch and verification fails closed.

```bash
# Historical v1.1.0 example: do not rerun or reuse this version.
git fetch origin main --tags
release_tag=v1.1.0
release_commit=$(git rev-parse origin/main)
git tag "$release_tag" "$release_commit"
git push origin "$release_tag"
gh release create "$release_tag" --repo abruption/session-peer \
  --target "$release_commit" --title "session-peer $release_tag" \
  --notes-file "docs/releases/$release_tag.md" --draft --latest
gh workflow run prepare-release.yml --repo abruption/session-peer \
  --ref main -f tag="$release_tag"
```

prepare-release.yml verifies source/ref/version/ancestry, builds twice reproducibly, inspects archives, tests isolated installations and audits dependencies. It attests and attaches exactly seven assets to an empty draft: wheel, sdist, session_peer.py, install.sh, SKILL.md, SHA256SUMS and release-provenance.json. The manifest covers five payloads; signed provenance covers the manifest and evidence too. No existing asset is overwritten. Review the successful preparation run, exact commit, seven files, hashes and attestations before publication. Draft attachment does not publish.

## Publish the locked GitHub release

Publish only with the owner's explicit authorization for this version. An existing instruction to complete this release satisfies the procedural approval requirement; do not demand a second confirmation solely because of this runbook. It does not replace the required human pypi environment review. Publishing locks the tag and assets and starts publish.yml.

```bash
# Historical v1.1.0 example: do not rerun or reuse this version.
gh release edit v1.1.0 --repo abruption/session-peer \
  --draft=false --prerelease=false --latest
```

publish.yml requires the repository owner, verifies exact tag/source/main ancestry, downloads the locked immutable assets and verifies their authenticated provenance and manifest. It never rebuilds or adds assets. Package installation checks and current dependency audits must pass again before the PyPI job. Preparation-time audit success is not current audit evidence.

## Human review of the pending PyPI deployment

1. #235: Observe the exact Actions run waiting on pypi before any upload. Record run URL/ID and attempt, tag, commit, SHA256SUMS, release-provenance.json and when the approval wait was actually observed. A workflow or artifact timestamp alone is not the start of that wait. Source tests and repository settings cannot prove the pause; record direct evidence for each release rather than inferring it.
2. The required human reviewer checks the candidate evidence and current Trusted Publisher/environment settings. In **Review deployments**, select **pypi** and explicitly choose **Approve and deploy** only when authorized. GitHub publication approval does not replace this review. When the deployment is pending, request the required human review and keep the environment gate intact.
3. To refuse upload, select **pypi**, explain the reason and choose **Reject**. If the expected pause or controls are absent, stop and cancel before upload. Preserve the rejected/cancelled run and resolve the cause; do not move the tag or reuse the version to evade rejection.
4. Record reviewer, decision, comment, timestamp and result. Retain upload and verification evidence. Rejection is neither successful publication nor successful approval-pause validation. Administrator bypass is exceptional and requires separate explicit owner authorization with recorded reason, actor, time, run, tag and commit.

## Verify publication or recover

Verify publish.yml and its PyPI verification succeeded for the exact tag/commit. Download both PyPI files, compare the exact file set and hashes with locked candidates/provenance, and install each independently in fresh environments. Recheck isolated version, JSON list on an initialized home, extras and pip check. Confirm stable/Latest and normal update selection of v1.1.0. Record evidence before closing the milestone; retain #161 as monitoring.

GitHub and PyPI publication are separate irreversible steps. An audit failure after GitHub publication can leave a locked release without PyPI files; preserve both runs and exact assets. Do not bypass audits, rerun uploads with modified artifacts, skip existing files or reuse versions. A partial 1.1.0 upload or mismatch stops promotion. Diagnose the first failed gate and fix forward through reviewed changes and a new version, normally 1.1.1. Yanking does not permit reuse.

## Verified standalone installation

A recent authenticated GitHub CLI must support gh attestation verify and signer workflow, source ref/digest, OIDC issuer and hosted-runner policy. The tested baseline is 2.102.0; the earliest version supporting all flags is unestablished. Repository/attestation read access suffices; publication permission is unnecessary. [GitHub CLI verifier source](https://github.com/cli/cli/blob/v2.102.0/pkg/cmd/attestation/verify/verify.go) documents the policy flags. Local fixtures prove policy/order/error behavior, not live signature acceptance.

The installer defaults to verified Latest immutable assets. --local-source explicitly trusts adjacent source; --main opts into unverified development source. Missing attestations or old unsigned releases fail closed; use pipx/uv/pip when verification is unavailable. Authenticate install.sh before execution:

```bash
set -eu
repo=abruption/session-peer
tag=$(gh api "repos/$repo/releases/latest" --jq \
  'if .immutable == true and .draft == false and .prerelease == false then .tag_name else error("no immutable stable release") end')
commit=$(gh api "repos/$repo/git/ref/tags/$tag" --jq '.object | select(.type == "commit") | .sha')
case "$commit" in ????????* ) ;; * ) echo "expected a lightweight release tag" >&2; exit 1 ;; esac
staging=$(mktemp -d)
trap 'rm -f "$staging/install.sh"; rmdir "$staging"' EXIT
curl --fail --location --proto '=https' --proto-redir '=https' \
  --max-filesize 262144 --max-time 30 \
  "https://github.com/$repo/releases/download/$tag/install.sh" -o "$staging/install.sh"
gh attestation verify "$staging/install.sh" --repo "$repo" \
  --signer-workflow "$repo/.github/workflows/prepare-release.yml" \
  --source-ref refs/heads/main --source-digest "$commit" \
  --cert-oidc-issuer https://token.actions.githubusercontent.com \
  --deny-self-hosted-runners --format json
sh "$staging/install.sh"
```

Downloads are capped at 8 MiB for standalone, 256 KiB for support files and 1 MiB for metadata. Authenticated manifest/provenance, exact tag/version and a staged --version check precede replacement. The sender downloads and verifies before SSH deployment; the destination needs SSH access, Python and a POSIX shell, but no Internet access or preinstalled session-peer CLI. Sending afterward also requires the target agent's native inbox or queue; installing runtime files does not create a receiving session. Verification failure leaves existing files untouched. Review the release notes for the SSH option allowlist, legacy pairing-binding review and Control login-session migration.
