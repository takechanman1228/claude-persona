"""Run the whole engine as a user would, against stand-in CLIs.

The unit tests cover the pieces. These tests start `simulate_survey.py` as a
real process with `claude` / `codex` replaced by tests/support/fake_cli.py,
and check what only a full run can show: every call is isolated and
tool-less, each persona is asked in its own call, and the files a run
promises are written. No model is called.
"""
from __future__ import annotations

import importlib.util
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ENGINE = REPO / "skills" / "persona" / "scripts" / "simulate_survey.py"
FAKE_CLI = REPO / "tests" / "support" / "fake_cli.py"
PANEL_DIR = REPO / "demo" / "running-shoes" / "personas"
DEMO_CONFIG = REPO / "demo" / "running-shoes" / "concept-test" / "config.json"

ANALYSIS_DEPS = all(
    importlib.util.find_spec(name) for name in ("pandas", "matplotlib", "seaborn")
)


def load_llm_backends():
    path = REPO / "skills" / "persona" / "scripts" / "llm_backends.py"
    spec = importlib.util.spec_from_file_location("llm_backends_e2e", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def following(argv: list[str], flag: str) -> str | None:
    return argv[argv.index(flag) + 1] if flag in argv[:-1] else None


# A full run needs a stand-in that receives the multi-line prompts the engine
# passes as arguments. A POSIX shell shim does; a Windows batch shim cannot,
# so the full runs are skipped there and Windows gets the dry runs instead.
FULL_RUN_UNSUPPORTED = os.name == "nt"
FULL_RUN_REASON = "a Windows batch shim cannot carry multi-line arguments"


class EngineTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.bin_dir = self.tmp / "bin"
        self.log_dir = self.tmp / "calls"
        self.out_dir = self.tmp / "out"
        self.bin_dir.mkdir()
        self.log_dir.mkdir()
        for role in ("claude", "codex"):
            if os.name == "nt":
                (self.bin_dir / f"{role}.cmd").write_text(
                    f'@"{sys.executable}" "{FAKE_CLI}" {role} %*\r\n', encoding="utf-8"
                )
                continue
            shim = self.bin_dir / role
            shim.write_text(
                f'#!/bin/sh\nexec "{sys.executable}" "{FAKE_CLI}" {role} "$@"\n',
                encoding="utf-8",
            )
            shim.chmod(shim.stat().st_mode | stat.S_IXUSR)
        manifest = json.loads((PANEL_DIR / "manifest.json").read_text(encoding="utf-8"))
        self.persona_names = [
            json.loads((PANEL_DIR / name).read_text(encoding="utf-8"))["persona"]["name"]
            for name in manifest["persona_files"]
        ]

    def run_engine(self, config: dict, backend: str, mode: str = "ok", analyze: bool = True,
                   extra_env: dict | None = None):
        config = {**config, "panel_dir": str(PANEL_DIR), "output_dir": str(self.out_dir)}
        config.pop("backend", None)
        config.pop("model", None)
        config_path = self.tmp / "config.json"
        config_path.write_text(json.dumps(config, ensure_ascii=False), encoding="utf-8")
        env = {
            **os.environ,
            "PATH": f"{self.bin_dir}{os.pathsep}{os.environ['PATH']}",
            "FAKE_CLI_LOG": str(self.log_dir),
            "FAKE_CLI_MODE": mode,
            "MPLBACKEND": "Agg",
            **(extra_env or {}),
        }
        command = [sys.executable, str(ENGINE), "--config", str(config_path), "--backend", backend]
        if analyze:
            command.append("--analyze")
        return subprocess.run(
            command, cwd=self.tmp, env=env, capture_output=True, text=True,
            encoding="utf-8", timeout=600,
        )

    def calls(self, kind: str | None = None) -> list[dict]:
        records = [
            json.loads(path.read_text(encoding="utf-8"))
            for path in sorted(self.log_dir.glob("call-*.json"))
        ]
        return [r for r in records if kind is None or r["kind"] == kind]

    def read_output(self, name: str):
        return json.loads((self.out_dir / name).read_text(encoding="utf-8"))

    def concept_config(self) -> dict:
        return json.loads(DEMO_CONFIG.read_text(encoding="utf-8"))

    def ask_config(self) -> dict:
        return {
            "survey_type": "ask",
            "topic": "Running shoes",
            "variables": {
                "category": "Running shoes",
                "user_question": "What frustrates you most about buying running shoes online?",
            },
        }

    def assert_one_call_per_persona(self):
        """Each persona is asked alone: its call names it and nobody else."""
        seen = []
        for call in self.calls("persona"):
            text = " ".join(call["argv"]) + call["stdin"]
            named = [name for name in self.persona_names if name in text]
            self.assertEqual(len(named), 1, f"a persona call named {named}")
            seen.append(named[0])
        self.assertEqual(sorted(seen), sorted(self.persona_names))

    def assert_complete_run(self, proc, survey_type: str):
        self.assertEqual(proc.returncode, 0, proc.stdout[-2000:] + proc.stderr[-2000:])
        results = self.read_output("results.json")
        self.assertEqual(
            sorted(r["name"] for r in results), sorted(self.persona_names)
        )
        metadata = self.read_output("run_metadata.json")
        self.assertIsNone(metadata["failure_stage"])
        self.assertEqual(len(metadata["per_persona"]), len(self.persona_names))
        for name in ("summary.json", "results.csv", "report.md"):
            self.assertTrue((self.out_dir / name).is_file(), f"{name} was not written")
        report = (self.out_dir / "report.md").read_text(encoding="utf-8")
        self.assertIn("FAKE-REPORT-BODY", report, "report.md is not the model-written report")
        if survey_type == "concept-test":
            self.assertTrue(list(self.out_dir.glob("chart_*.png")), "no charts were written")
            for entry in results:
                self.assertIn(entry["responses"]["preferred_option"], {"A", "B", "C"})
                self.assertIn(entry["responses"]["purchase_likelihood"], {1, 2, 3, 4, 5})
        self.assert_one_call_per_persona()
        self.assertEqual(len(self.calls("preflight")), 1)
        self.assertEqual(len(self.calls("adherence")), len(self.persona_names))
        self.assertEqual(len(self.calls("report")), 1)
        return metadata

    def assert_claude_calls_are_isolated(self):
        for call in self.calls():
            argv = call["argv"]
            self.assertIn("-p", argv)
            self.assertEqual(following(argv, "--tools"), "", f"{call['kind']} call has tools")
            self.assertIn("--safe-mode", argv, f"{call['kind']} call is not isolated")
            self.assertIn("--no-session-persistence", argv)

    def assert_codex_calls_are_isolated(self):
        # The engine's own list, plus the ones that matter most written out
        # here, so that emptying the list in the engine cannot pass.
        overrides = set(load_llm_backends().CODEX_NO_TOOLS_OVERRIDES) | {
            "features.shell_tool=false",
            "features.apps=false",
            "features.plugins=false",
            "features.multi_agent=false",
            'web_search="disabled"',
            "mcp_servers={}",
        }
        for call in self.calls():
            argv = call["argv"]
            self.assertEqual(following(argv, "-s"), "read-only")
            self.assertEqual(following(argv, "-a"), "never")
            self.assertIn("--ephemeral", argv)
            self.assertIn("--ignore-user-config", argv, f"{call['kind']} call loads user config")
            passed = {argv[i + 1] for i, arg in enumerate(argv[:-1]) if arg == "-c"}
            self.assertFalse(overrides - passed, f"{call['kind']} call is missing overrides")
            self.assertEqual(call["cwd_entries"], [], "a codex call ran in a non-empty directory")



class DryRunTests(EngineTestCase):
    """Runs on every platform, Windows included."""

    def test_every_published_config_builds_its_prompts(self):
        """A dry run of each shipped config: the panel loads and the prompt is built."""
        configs = sorted((REPO / "configs").glob("*.json")) + sorted(
            (REPO / "demo").glob("**/config.json")
        )
        self.assertGreaterEqual(len(configs), 8)
        env = {**os.environ, "PATH": f"{self.bin_dir}{os.pathsep}{os.environ['PATH']}",
               "FAKE_CLI_LOG": str(self.log_dir)}
        for config in configs:
            with self.subTest(config=str(config.relative_to(REPO))):
                proc = subprocess.run(
                    [sys.executable, str(ENGINE), "--config", str(config), "--dry-run"],
                    cwd=REPO, env=env, capture_output=True, text=True,
                    encoding="utf-8", timeout=120,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr[-1500:])
                self.assertNotIn("{{", proc.stdout, "a template placeholder was left unfilled")
                first_persona = json.loads(config.read_text(encoding="utf-8"))["panel_dir"]
                manifest = json.loads(
                    (REPO / first_persona / "manifest.json").read_text(encoding="utf-8")
                )
                names = [
                    json.loads((REPO / first_persona / f).read_text(encoding="utf-8"))["persona"]["name"]
                    for f in manifest["persona_files"]
                ]
                self.assertTrue(
                    any(name in proc.stdout for name in names),
                    "the previewed prompt names no persona from the panel",
                )
        self.assertEqual(self.calls("persona"), [], "a dry run called the model")

    def test_non_ascii_panel_works_without_a_utf8_locale(self):
        """Non-ASCII persona files and output under the C locale, as on a bare server."""
        env = {**os.environ, "PATH": f"{self.bin_dir}{os.pathsep}{os.environ['PATH']}",
               "LC_ALL": "C", "LANG": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}
        env.pop("PYTHONIOENCODING", None)
        config = REPO / "demo" / "japan-meeting-ai" / "concept-test" / "config.json"
        proc = subprocess.run(
            [sys.executable, str(ENGINE), "--config", str(config), "--dry-run"],
            cwd=REPO, env=env, capture_output=True, timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", "replace")[-1500:])
        # The heading carries an em dash: it must arrive as UTF-8, not mangled.
        self.assertIn("DRY RUN — Prompt for", proc.stdout.decode("utf-8"))


@unittest.skipIf(FULL_RUN_UNSUPPORTED, FULL_RUN_REASON)
class SimulationOnlyTests(EngineTestCase):
    """The simulation needs nothing beyond the standard library."""

    def test_simulation_runs_without_the_analysis_step(self):
        proc = self.run_engine(self.concept_config(), "claude-cli", analyze=False)
        self.assertEqual(proc.returncode, 0, proc.stdout[-2000:] + proc.stderr[-2000:])
        results = self.read_output("results.json")
        self.assertEqual(sorted(r["name"] for r in results), sorted(self.persona_names))
        self.assertIsNone(self.read_output("run_metadata.json")["failure_stage"])
        self.assert_one_call_per_persona()
        self.assert_claude_calls_are_isolated()
        self.assertEqual(self.calls("report"), [])


@unittest.skipIf(FULL_RUN_UNSUPPORTED, FULL_RUN_REASON)
@unittest.skipUnless(ANALYSIS_DEPS, "analysis dependencies are not installed")
class EndToEndTests(EngineTestCase):
    def test_concept_test_on_claude(self):
        proc = self.run_engine(self.concept_config(), "claude-cli")
        metadata = self.assert_complete_run(proc, "concept-test")
        self.assert_claude_calls_are_isolated()
        self.assertEqual(metadata["actual_model_ids"], ["fake-model-1"])
        self.assertGreater(metadata["total_cost_usd"], 0)

    def test_ask_on_claude_writes_the_report_in_the_requested_language(self):
        config = {**self.ask_config(), "report_language": "Japanese"}
        proc = self.run_engine(config, "claude-cli")
        self.assert_complete_run(proc, "ask")
        self.assert_claude_calls_are_isolated()
        self.assertIn("Write the whole report in Japanese", self.calls("report")[0]["stdin"])

    def test_concept_test_on_codex(self):
        proc = self.run_engine(self.concept_config(), "codex-cli")
        self.assert_complete_run(proc, "concept-test")
        self.assert_codex_calls_are_isolated()

    def test_ask_on_codex(self):
        proc = self.run_engine(self.ask_config(), "codex-cli")
        self.assert_complete_run(proc, "ask")
        self.assert_codex_calls_are_isolated()

    def test_failed_preflight_stops_before_any_persona_is_asked(self):
        proc = self.run_engine(self.concept_config(), "claude-cli", mode="preflight-fail")
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(self.calls("persona"), [])
        self.assertEqual(self.read_output("run_metadata.json")["failure_stage"], "preflight")
        self.assertIn("Not logged in", proc.stderr)
        self.assertFalse((self.out_dir / "report.md").exists())

    def test_invalid_answer_is_retried_and_never_saved(self):
        proc = self.run_engine(self.concept_config(), "claude-cli", mode="invalid-once")
        self.assertEqual(proc.returncode, 0, proc.stdout[-2000:] + proc.stderr[-2000:])
        results = self.read_output("results.json")
        self.assertEqual(len(results), len(self.persona_names))
        for entry in results:
            self.assertTrue(entry["responses"]["reasoning"].strip())
        metadata = self.read_output("run_metadata.json")
        self.assertEqual({p["attempts"] for p in metadata["per_persona"]}, {2})
        self.assertEqual(len(self.calls("persona")), 2 * len(self.persona_names))

    def test_answer_that_fails_the_persona_check_is_regenerated(self):
        proc = self.run_engine(self.concept_config(), "claude-cli", mode="adherence-fail-once")
        self.assertEqual(proc.returncode, 0, proc.stdout[-2000:] + proc.stderr[-2000:])
        count = len(self.persona_names)
        checks = self.read_output("run_metadata.json")["adherence_checks"]
        self.assertEqual(checks["retried"], count)
        self.assertEqual(checks["passed_first_try"], 0)
        self.assertEqual(checks["passed_after_retry"], count)
        self.assertEqual(len(self.calls("adherence")), 2 * count)
        persona_calls = self.calls("persona")
        self.assertEqual(len(persona_calls), 2 * count)
        with_feedback = [c for c in persona_calls if "FAKE-FEEDBACK" in " ".join(c["argv"]) + c["stdin"]]
        self.assertEqual(len(with_feedback), count, "the judge's feedback did not reach the retry")
        self.assertEqual(len(self.read_output("results.json")), count)

    def test_run_fails_when_most_personas_never_answer_validly(self):
        valid = self.persona_names[:3]
        config = {**self.concept_config(), "max_concurrency": len(self.persona_names)}
        proc = self.run_engine(
            config, "claude-cli", mode="invalid-unless-named",
            extra_env={"FAKE_CLI_VALID_NAMES": "|".join(valid)},
        )
        self.assertNotEqual(proc.returncode, 0, "a run with 3 of 15 answers reported success")
        metadata = self.read_output("run_metadata.json")
        self.assertEqual(metadata["failure_stage"], "insufficient_responses")
        self.assertEqual(
            sorted(r["name"] for r in self.read_output("results.json")), sorted(valid)
        )
        self.assertFalse((self.out_dir / "report.md").exists(), "analysis ran on a failed run")
        self.assertEqual(self.calls("report"), [])


if __name__ == "__main__":
    unittest.main()
