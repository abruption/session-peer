"""Structural contracts for release-critical GitHub Actions workflows."""

from pathlib import Path
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import textwrap
import unittest
import venv


ROOT = Path(__file__).resolve().parents[2]
ACTION_REF = re.compile(r"^\s*(?:-\s+)?uses: ([^\s#]+)", re.MULTILINE)
FULL_SHA = re.compile(r"[0-9a-f]{40}")
JOB = re.compile(r"^  ([a-z][a-z0-9-]*):\s*$", re.MULTILINE)


class ReleaseWorkflows(unittest.TestCase):
    def installed_runtime_checks(self, name):
        text = (ROOT / ".github/workflows" / name).read_text()
        return re.findall(
            r'^\s*(test "\$\((/tmp/[^\s]+/bin/python) ([^\n]+)\)" = "\$RELEASE_VERSION")$',
            text, re.MULTILINE)

    def test_release_install_probes_use_isolated_virtualenv_imports_and_exact_cli_versions(self):
        probes = set()
        for name, expected in (("prepare-release.yml", 2), ("publish.yml", 4)):
            text = (ROOT / ".github/workflows" / name).read_text()
            checks = self.installed_runtime_checks(name)
            self.assertEqual(len(checks), expected, name)
            for _, python, arguments in checks:
                tokens = shlex.split(arguments)
                self.assertEqual(tokens[:2], ["-I", "-c"], name)
                probes.add(tokens[2])
                cli = python.removesuffix("python") + "session-peer"
                self.assertIn(f'test "$({cli} --version)" = "session-peer $RELEASE_VERSION"', text, name)
        self.assertEqual(len(probes), 1, "all six release checks must verify the same import contract")
        for name, expected in (("ci.yml", 1), ("prepare-release.yml", 3), ("publish.yml", 5)):
            text = (ROOT / ".github/workflows" / name).read_text()
            probes = re.findall(r"/tmp/[^\s]+/bin/python ([^\n]+)", text)
            self.assertEqual(len(probes), expected, name)
            for arguments in probes:
                self.assertTrue(arguments.startswith("-I -c "), (name, arguments))

    @unittest.skipIf(os.name == "nt", "release checks use POSIX shell")
    def test_release_install_checks_reject_real_virtualenv_shadowing_from_checkout(self):
        with tempfile.TemporaryDirectory(prefix="release-installed-import-") as temporary:
            root = Path(temporary)
            environment = root / "venv"
            # This is an import-origin fixture, not a fresh pip/artifact installation.
            venv.EnvBuilder(with_pip=False, symlinks=True).create(environment)
            python = str(environment / "bin/python")
            installed_directory = Path(subprocess.run(
                [python, "-I", "-c", 'import sysconfig; print(sysconfig.get_path("purelib"))'],
                cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip())
            installed = installed_directory / "session_peer.py"
            version = re.search(r'^__version__ = "([^"]+)"$',
                                (ROOT / "session_peer.py").read_text(), re.MULTILINE).group(1)
            installed.write_text('__version__ = "0.0.0"\n')
            env = {**os.environ, "RELEASE_VERSION": version, "PYTHONPATH": str(ROOT)}
            old = subprocess.run(
                [python, "-c", 'import session_peer; print(session_peer.__version__); print(session_peer.__file__)'],
                cwd=ROOT, env=env, check=True, capture_output=True, text=True)
            self.assertEqual(old.stdout.splitlines(), [version, str(ROOT / "session_peer.py")])
            checks = [check for name in ("prepare-release.yml", "publish.yml")
                      for check in self.installed_runtime_checks(name)]
            self.assertEqual(len(checks), 6)
            command, original_python, arguments = checks[0]
            old_command = command.replace(arguments, "-c 'import session_peer; print(session_peer.__version__)'", 1)
            old_check = subprocess.run(
                ["sh", "-c", old_command.replace(original_python, shlex.quote(python), 1)],
                cwd=ROOT, env=env, capture_output=True, text=True)
            self.assertEqual(old_check.returncode, 0, old_check.stderr)
            for mode in ("wrong-version", "installed-version", "outside-site-packages"):
                if mode == "installed-version":
                    installed.write_text(f'__version__ = {version!r}\n# matching installed module\n')
                elif mode == "outside-site-packages":
                    installed.write_text(f'__version__ = {version!r}\n__file__ = {str(ROOT / "session_peer.py")!r}\n')
                for command, original_python, _ in checks:
                    with self.subTest(mode=mode, python=original_python):
                        done = subprocess.run(
                            ["sh", "-c", command.replace(original_python, shlex.quote(python), 1)],
                            cwd=ROOT, env=env, capture_output=True, text=True)
                        self.assertEqual(done.returncode == 0, mode == "installed-version", done.stderr)

    def test_control_matrix_keeps_linux_versions_and_release_gate(self):
        ci = (ROOT / ".github/workflows/ci.yml").read_text()
        job = ci.split("\n  relay-control:\n", 1)[1].split("\n  test:\n", 1)[0]
        self.assertIn("os: [ubuntu-latest]", job)
        versions = re.findall(r"^ +node-version: (.+)$", job, re.MULTILINE)
        self.assertEqual(versions, ["${{ matrix.node }}"])
        engines = json.loads((ROOT / "control/package.json").read_text())["engines"]["node"]
        minimums = [minimum.lstrip("^") for minimum in engines.split(" || ")]
        node_axis = re.search(r"^        node: \[([^\n\]]+)\]$", job, re.MULTILINE)
        self.assertIsNotNone(node_axis)
        self.assertCountEqual(json.loads("[" + node_axis[1].replace("'", '"') + "]"),
                              [minimum.split(".")[0] for minimum in minimums] + minimums)
        self.assertIn("RELAY_CONTROL: ${{ needs.relay-control.result }}", ci)
        self.assertIn('"$RELAY_CONTROL"', ci)
        check = (ROOT / ".github/actions/check-control/action.yml").read_text()
        self.assertIn("npm ci --engine-strict", check)
        self.assertIn("npm run typecheck", check)
        self.assertIn("npm test", check)
        self.assertIn("npm audit --omit=dev", check)
        self.assertIn("SESSION_PEER_CONTROL_INTEGRATION: '1'", check)
        self.assertNotIn("continue-on-error", job + check)
        for ref in ACTION_REF.findall(check):
            self.assertRegex(ref.partition("@")[2], FULL_SHA)

    def test_hosted_workflows_keep_windows_steering_and_omit_macos_runner_labels(self):
        workflows = ROOT / ".github/workflows"
        for path in sorted(workflows.glob("*.y*ml")):
            with self.subTest(workflow=path.name):
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"(?i)\bmacos-[a-z0-9][a-z0-9-]*\b")
        ci = (workflows / "ci.yml").read_text(encoding="utf-8")
        job = ci.split("\n  native-steering:\n", 1)[1].split("\n  relay-control:\n", 1)[0]
        self.assertIn("name: native steering (windows-latest)", job)
        self.assertIn("runs-on: windows-latest", job)
        self.assertIn("Get-FileHash", job)
        self.assertIn("experiments/codex_steering/platform_fixture.py", job)

    def test_control_resolves_major_versions_with_a_security_floor(self):
        action = (ROOT / ".github/actions/check-control/action.yml").read_text()
        script = textwrap.dedent(action.split("python - <<'PY'\n", 1)[1].split("\n        PY", 1)[0])
        self.assertIn("node-version: ${{ steps.runtime.outputs.version }}", action)
        self.assertIn("check-latest: ${{ startsWith(steps.runtime.outputs.version, '^') }}", action)
        cases = {"22": "^22.24.0", "24": "^24.24.0", "26": "^26.15.1",
                 "26.15.1": "26.15.1", "26.15.0": None, "27": None}
        with tempfile.TemporaryDirectory() as tmp:
            for request, expected in cases.items():
                with self.subTest(request=request):
                    output = Path(tmp) / request
                    result = subprocess.run(
                        [sys.executable, "-c", script], cwd=ROOT, text=True, capture_output=True,
                        env={**os.environ, "REQUESTED_NODE": request, "GITHUB_OUTPUT": str(output)},
                    )
                    if expected is None:
                        self.assertNotEqual(result.returncode, 0)
                        self.assertFalse(output.exists())
                    else:
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(output.read_text().strip(), f"version={expected}")

    def test_core_matrix_installs_only_the_pinned_source_test_dependency(self):
        requirements = ROOT / ".github/requirements"
        declared = [line for line in (requirements / "test.txt").read_text().splitlines()
                    if line and not line.startswith("#")]
        build_pin = re.findall(r"^packaging==[^\s]+$", (requirements / "build.txt").read_text(), re.MULTILINE)
        self.assertEqual(len(build_pin), 1)
        self.assertEqual(declared, build_pin, "test packaging pin must track the release build verifier")
        text = (ROOT / ".github/workflows/ci.yml").read_text()
        matrix = text.split("\n  test:\n", 1)[1].split("\n  docs:\n", 1)[0]
        install = "run: python -m pip install --requirement .github/requirements/test.txt"
        self.assertIn(install, matrix)
        self.assertNotIn("--requirement .github/requirements/build.txt", matrix)
        self.assertLess(matrix.index(install), matrix.index("- name: Distribution source tests"))
        self.assertLess(matrix.index(install), matrix.index("- name: Complete default discovery contract"))

    def test_ssh_handshake_dependency_is_test_only_and_scoped(self):
        requirements = ROOT / ".github/requirements"
        declared = [line for line in (requirements / "ssh-test.txt").read_text().splitlines()
                    if line and not line.startswith("#")]
        self.assertEqual(declared, ["paramiko==5.1.0"])
        text = (ROOT / ".github/workflows/ci.yml").read_text()
        self.assertIn("if: matrix.os != 'windows-latest' && matrix.python == '3.13'", text)
        self.assertIn("run: python -m pip install --requirement .github/requirements/ssh-test.txt", text)
        self.assertNotIn("paramiko", (ROOT / "pyproject.toml").read_text())

    def test_every_release_checkout_uses_the_immutable_event_commit(self):
        for name, count in (("prepare-release.yml", 4), ("publish.yml", 6)):
            text = (ROOT / ".github/workflows" / name).read_text()
            checkouts = re.findall(
                r"^      - uses: actions/checkout@[^\n]+\n"
                r"        with:\n((?:^          [^\n]+\n)+)", text, re.MULTILINE)
            self.assertEqual(len(checkouts), count, name)
            for checkout in checkouts:
                self.assertIn("          ref: ${{ github.sha }}\n", checkout, name)
            # Trusted code must still bind the named tag and main ancestry to that SHA.
            build = text.split("\n  test-wheel:", 1)[0]
            self.assertIn("RELEASE_SHA: ${{ github.sha }}", build)
            self.assertIn('--expected-sha "$RELEASE_SHA"', build)
            self.assertIn("release_artifacts.py verify-source", build)

    def test_every_third_party_action_is_commit_pinned(self):
        for workflow in sorted((ROOT / ".github/workflows").glob("*.yml")):
            relative = workflow.relative_to(ROOT)
            text = workflow.read_text(encoding="utf-8")
            refs = ACTION_REF.findall(text)
            self.assertTrue(refs, relative)
            for action in refs:
                if action.startswith("./"):
                    continue
                ref = action.partition("@")[2]
                self.assertIsNotNone(
                    FULL_SHA.fullmatch(ref), f"{relative}: unpinned action {action}"
                )

    def test_assets_are_attested_on_main_and_attached_before_publication(self):
        prepare = (ROOT / ".github/workflows/prepare-release.yml").read_text()
        publish = (ROOT / ".github/workflows/publish.yml").read_text()
        self.assertIn("workflow_dispatch:", prepare)
        self.assertIn('"$GITHUB_REF" != refs/heads/main', prepare)
        self.assertIn('"$GITHUB_ACTOR" != "$GITHUB_REPOSITORY_OWNER"', prepare)
        self.assertIn("group: prepare-release-${{ inputs.tag }}", prepare)
        self.assertIn("cancel-in-progress: false", prepare)
        self.assertIn("--expected-sha", prepare)
        self.assertIn("subject-path: 'dist/*'", prepare)
        self.assertIn("release.get('isDraft') is True", prepare)
        self.assertIn("release.get('assets') == []", prepare)
        self.assertIn('gh release view "$RELEASE_TAG"', prepare)
        self.assertIn("--json isDraft,isPrerelease,tagName,targetCommitish,assets", prepare)
        self.assertNotIn('gh api "repos/$GITHUB_REPOSITORY/releases/tags/$RELEASE_TAG"', prepare)
        self.assertIn('gh release upload "$RELEASE_TAG" dist/*', prepare)
        self.assertNotIn("--draft=false", prepare)
        self.assertNotIn("    if: ${{ github.repository", publish)
        self.assertIn("Require owner publication (fail rather than silently skip)", publish)
        self.assertIn("exit 1", publish.split("  test-wheel:")[0])
        self.assertIn("download_release.py", publish)
        self.assertNotIn("python -m build", publish)
        self.assertNotIn("gh release upload", publish)

    def test_action_ref_detection_includes_named_and_unpinned_steps(self):
        text = """      - uses: actions/checkout@main
      - name: Upload evidence
        uses: actions/upload-artifact
      - uses: ./local-action
"""
        self.assertEqual(
            ["actions/checkout@main", "actions/upload-artifact", "./local-action"],
            ACTION_REF.findall(text),
        )

    def test_both_prepare_and_publication_keep_dependency_audit_gates(self):
        for name, consumer in (("prepare-release.yml", "attach-draft"), ("publish.yml", "publish")):
            text = (ROOT / ".github/workflows" / name).read_text()
            self.assertIn("python -m pip_audit --path", text)
            self.assertIn("npm audit --omit=dev", text)
            block = re.split(r"\n  [a-z][a-z0-9-]*:\n", text.split("\n  " + consumer + ":", 1)[1], maxsplit=1)[0]
            self.assertIn("dependency-audit", block)

    def test_draft_guard_requires_view_metadata_empty_assets_and_exact_sha(self):
        text = (ROOT / ".github/workflows/prepare-release.yml").read_text()
        code = textwrap.dedent(text.split("python - <<'PY'\n", 1)[1].split("\n          PY", 1)[0])
        base = {"isDraft": True, "isPrerelease": False, "tagName": "v1.2.3",
                "targetCommitish": "a" * 40, "assets": []}
        cases = [({}, True), ({"isPrerelease": True}, True), ({"isDraft": False}, False),
                 ({"tagName": "v1.2.4"}, False), ({"targetCommitish": "main"}, False),
                 ({"targetCommitish": "b" * 40}, False), ({"assets": [{}]}, False), ({"assets": None}, False)]
        for change, success in cases:
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                (Path(temporary) / "draft.json").write_text(json.dumps({**base, **change}))
                env = {**os.environ, "RELEASE_TAG": "v1.2.3", "GITHUB_SHA": "a" * 40}
                # Security validation must remain active even with assertions disabled.
                done = subprocess.run([sys.executable, "-O", "-c", code], cwd=temporary,
                                      env=env, capture_output=True, text=True)
                self.assertEqual(done.returncode == 0, success, done.stderr)

    def test_release_gate_needs_every_other_ci_job(self):
        text = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        jobs = set(JOB.findall(text.split("\njobs:\n", 1)[1]))
        match = re.search(r"^  release-gate:\n(?:^    .*\n)*?^    needs: \[([^]]+)\]$", text, re.MULTILINE)
        self.assertIsNotNone(match, "release-gate must use a reviewable inline needs list")
        dependencies = {item.strip() for item in match.group(1).split(",")}
        self.assertEqual(dependencies, jobs - {"release-gate"})
        self.assertIn("    name: release gate\n", text)
        self.assertIn("    if: ${{ always() }}\n", text)

    def test_ci_coalesces_initial_pr_runs_and_isolates_reruns_and_main(self):
        text = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"^[ \t]*concurrency:", text, re.MULTILINE)), 1)
        header = text.split("\njobs:\n", 1)[0]
        block = re.search(r"^concurrency:\n((?:^  [^\n]+\n)+)", header, re.MULTILINE)
        self.assertIsNotNone(block)
        self.assertEqual(
            block.group(1),
            "  group: ci-${{ github.event_name == 'pull_request' && github.run_attempt == '1' "
            "&& format('pr-{0}', github.event.pull_request.number) || format('run-{0}', github.run_id) }}\n"
            "  cancel-in-progress: ${{ github.event_name == 'pull_request' && github.run_attempt == '1' }}\n",
        )


if __name__ == "__main__":
    unittest.main()
