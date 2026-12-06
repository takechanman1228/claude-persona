"""The published demos and configs must agree with themselves.

Readers judge the skill by `demo/`. These tests catch a results file that no
longer matches its panel, a summary that no longer matches its results, and a
panel that the skill's own quality gate would reject.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
VALIDATE_PANEL = REPO / "skills" / "persona" / "scripts" / "validate_panel.py"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def tracked_json_files() -> list[Path]:
    """JSON files under version control (falls back to a scan without git)."""
    try:
        listed = subprocess.run(
            ["git", "ls-files", "-z", "*.json"],
            cwd=REPO, capture_output=True, text=True, check=True,
        ).stdout.split("\0")
        files = [REPO / name for name in listed if name]
        if files:
            return [f for f in files if f.is_file()]
    except (OSError, subprocess.CalledProcessError):
        pass
    roots = [".claude-plugin", ".agents", "configs", "demo", "skills"]
    found = [p for root in roots for p in (REPO / root).rglob("*.json")]
    return found + [REPO / "plugin.json"]


def panel_dirs() -> list[Path]:
    return sorted(p.parent for p in (REPO / "demo").glob("**/personas/manifest.json")
                  if "_archive" not in p.parts)


def result_dirs() -> list[Path]:
    return sorted(p.parent for p in (REPO / "demo").glob("**/results/results.json")
                  if "_archive" not in p.parts)


def panel_names(panel_dir: Path) -> set[str]:
    manifest = load(panel_dir / "manifest.json")
    return {load(panel_dir / name)["persona"]["name"] for name in manifest["persona_files"]}


def panel_for(results_dir: Path) -> Path:
    """The panel a results folder was run against."""
    config = results_dir.parent / "config.json"
    if config.is_file():
        return REPO / load(config)["panel_dir"]
    return results_dir.parent.parent / "personas"


class TrackedJsonTests(unittest.TestCase):
    def test_every_json_file_parses(self):
        files = tracked_json_files()
        self.assertGreater(len(files), 20)
        for path in files:
            with self.subTest(path=str(path.relative_to(REPO))):
                load(path)


class PublishedPanelTests(unittest.TestCase):
    def test_every_demo_panel_passes_the_quality_gate(self):
        panels = panel_dirs()
        self.assertGreaterEqual(len(panels), 4)
        for panel in panels:
            with self.subTest(panel=str(panel.relative_to(REPO))):
                proc = subprocess.run(
                    [sys.executable, str(VALIDATE_PANEL), "--panel-dir", str(panel), "--json"],
                    capture_output=True, text=True, timeout=120,
                )
                self.assertEqual(proc.returncode, 0, proc.stdout[-1500:] + proc.stderr[-1500:])
                self.assertTrue(json.loads(proc.stdout)["overall_pass"])


class PublishedResultsTests(unittest.TestCase):
    def test_results_match_their_panel(self):
        dirs = result_dirs()
        self.assertGreaterEqual(len(dirs), 8)
        for results_dir in dirs:
            with self.subTest(results=str(results_dir.relative_to(REPO))):
                results = load(results_dir / "results.json")
                names = [entry["name"] for entry in results]
                self.assertEqual(len(names), len(set(names)), "a persona appears twice")
                self.assertEqual(set(names), panel_names(panel_for(results_dir)))
                self.assertTrue((results_dir / "report.md").is_file())

    def test_summary_counts_match_results(self):
        for results_dir in result_dirs():
            with self.subTest(results=str(results_dir.relative_to(REPO))):
                results = load(results_dir / "results.json")
                summary = load(results_dir / "summary.json")
                if "total_respondents" in summary:
                    self.assertEqual(summary["total_respondents"], len(results))
                if "overall_preference" in summary:
                    recount = Counter(entry["responses"]["preferred_option"] for entry in results)
                    self.assertEqual(summary["overall_preference"], dict(recount))

    def test_concept_test_answers_are_among_the_options_shown(self):
        for results_dir in result_dirs():
            config_path = results_dir.parent / "config.json"
            if not config_path.is_file():
                continue
            config = load(config_path)
            if config["survey_type"] != "concept-test":
                continue
            options = set(re.findall(r"^\*\*([A-Z]):", config["variables"]["concepts"], re.M))
            with self.subTest(results=str(results_dir.relative_to(REPO))):
                self.assertGreaterEqual(len(options), 2)
                for entry in load(results_dir / "results.json"):
                    responses = entry["responses"]
                    self.assertIn(responses["preferred_option"], options, entry["name"])
                    likelihood = responses.get("purchase_likelihood")
                    if likelihood is not None:
                        self.assertTrue(1 <= likelihood <= 5, entry["name"])


if __name__ == "__main__":
    unittest.main()
