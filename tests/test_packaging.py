"""Packaging checks: the skill stays portable and the manifests stay in sync.

Run from repository root:
    python3 -m unittest tests/test_packaging.py
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO_ROOT / "skills" / "persona"
SKILL_MD = SKILL_DIR / "SKILL.md"

# Fields defined by the Agent Skills specification (agentskills.io). Anything
# else is host-specific and makes other hosts reject or ignore the skill.
SPEC_FRONTMATTER_FIELDS = {
    "name",
    "description",
    "license",
    "compatibility",
    "metadata",
    "allowed-tools",
}


def _load_json(relative_path: str) -> dict:
    return json.loads((REPO_ROOT / relative_path).read_text(encoding="utf-8"))


def _split_skill() -> tuple[str, str]:
    text = SKILL_MD.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.DOTALL)
    assert match, "SKILL.md must start with YAML frontmatter"
    return match.group(1), match.group(2)


def _frontmatter_scalar(frontmatter: str, key: str) -> str:
    """Read a top-level scalar, joining a folded (`>-`) block into one line."""
    lines = frontmatter.splitlines()
    for index, line in enumerate(lines):
        if not line.startswith(f"{key}:"):
            continue
        value = line.split(":", 1)[1].strip()
        if value not in (">", ">-", "|", "|-"):
            return value.strip("\"'")
        block = []
        for continuation in lines[index + 1:]:
            if continuation and not continuation.startswith(" "):
                break
            block.append(continuation.strip())
        return " ".join(part for part in block if part)
    raise AssertionError(f"frontmatter has no `{key}` field")


class SkillFrontmatterTests(unittest.TestCase):
    def setUp(self):
        self.frontmatter, self.body = _split_skill()

    def test_only_spec_fields_are_used(self):
        top_level = {
            line.split(":", 1)[0]
            for line in self.frontmatter.splitlines()
            if line and not line.startswith((" ", "#"))
        }
        self.assertLessEqual(top_level, SPEC_FRONTMATTER_FIELDS)

    def test_name_matches_directory_and_spec_rules(self):
        name = _frontmatter_scalar(self.frontmatter, "name")
        self.assertEqual(name, SKILL_DIR.name)
        self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(name), 64)

    def test_description_fits_the_spec_limit(self):
        description = _frontmatter_scalar(self.frontmatter, "description")
        self.assertGreater(len(description), 0)
        self.assertLessEqual(len(description), 1024)

    def test_compatibility_fits_the_spec_limit(self):
        compatibility = _frontmatter_scalar(self.frontmatter, "compatibility")
        self.assertLessEqual(len(compatibility), 500)

    def test_body_stays_under_the_recommended_length(self):
        self.assertLess(len(self.body.splitlines()), 500)


class SkillSelfContainedTests(unittest.TestCase):
    def test_runtime_directories_live_inside_the_skill(self):
        for name in ("scripts", "references", "templates"):
            self.assertTrue((SKILL_DIR / name).is_dir(), name)
            self.assertFalse(
                (REPO_ROOT / name).exists(),
                f"{name}/ at the repository root is not installed with the skill",
            )

    def test_files_named_in_skill_md_exist(self):
        _, body = _split_skill()
        referenced = set(
            re.findall(r"`((?:references|scripts|templates)/[\w./-]+\.\w+)`", body)
        )
        referenced |= {
            f"scripts/{name}"
            for name in re.findall(r"<skill-dir>/scripts/([\w-]+\.py)", body)
        }
        self.assertTrue(referenced)
        missing = sorted(path for path in referenced if not (SKILL_DIR / path).exists())
        self.assertEqual(missing, [])

    def test_engine_prompt_files_exist(self):
        for path in (
            "references/simulation-prompt.md",
            "references/adherence-check-prompt.md",
            "templates/concept_test.md",
            "templates/ask.md",
        ):
            self.assertTrue((SKILL_DIR / path).is_file(), path)


class ManifestConsistencyTests(unittest.TestCase):
    def setUp(self):
        self.claude_plugin = _load_json(".claude-plugin/plugin.json")
        self.claude_marketplace = _load_json(".claude-plugin/marketplace.json")
        self.portable_plugin = _load_json("plugin.json")
        self.codex_marketplace = _load_json(".agents/plugins/marketplace.json")

    def test_plugin_name_is_the_same_everywhere(self):
        name = self.claude_plugin["name"]
        self.assertEqual(self.portable_plugin["name"], name)
        self.assertEqual(self.claude_marketplace["plugins"][0]["name"], name)
        self.assertEqual(self.codex_marketplace["plugins"][0]["name"], name)

    def test_icon_paths_point_at_files_inside_the_skill(self):
        interface = self.portable_plugin["extensions"]["com.openai"]["interface"]
        plugin_icons = [
            self.claude_plugin["icon"],
            interface["composerIcon"],
            interface["logo"],
        ]
        for path in plugin_icons:
            self.assertTrue(path.startswith("./skills/persona/"), path)
            self.assertTrue((REPO_ROOT / path).is_file(), path)

        openai_yaml = (SKILL_DIR / "agents" / "openai.yaml").read_text()
        for key in ("icon_small", "icon_large"):
            match = re.search(rf'^\s*{key}:\s*"(\./[^"]+)"', openai_yaml, re.M)
            self.assertIsNotNone(match, key)
            self.assertTrue((SKILL_DIR / match.group(1)).is_file(), match.group(1))

    def test_plugin_name_is_not_reserved(self):
        name = self.claude_plugin["name"]
        self.assertFalse(
            name.startswith(("claude-", "anthropic-", "anthropics-", "cc-plugin-")),
            "Claude Code rejects plugin names with these prefixes",
        )

    def test_old_plugin_name_is_migrated(self):
        self.assertEqual(
            self.claude_marketplace["renames"].get("claude-persona"),
            self.claude_plugin["name"],
        )

    def test_marketplace_name_is_the_same_for_both_hosts(self):
        self.assertEqual(
            self.claude_marketplace["name"], self.codex_marketplace["name"]
        )

    def test_version_is_the_same_everywhere(self):
        version = self.claude_plugin["version"]
        frontmatter, _ = _split_skill()
        skill_version = re.search(r'^\s+version:\s*"?([\d.]+)"?\s*$', frontmatter, re.M)
        install_sh = (REPO_ROOT / "install.sh").read_text(encoding="utf-8")
        install_ps1 = (REPO_ROOT / "install.ps1").read_text(encoding="utf-8")

        self.assertEqual(self.portable_plugin["version"], version)
        self.assertEqual(self.claude_marketplace["plugins"][0]["version"], version)
        self.assertIsNotNone(skill_version)
        self.assertEqual(skill_version.group(1), version)
        self.assertIn(f'VERSION="{version}"', install_sh)
        self.assertIn(f'$Version = "{version}"', install_ps1)
        self.assertIn(
            f"## [{version}]",
            (REPO_ROOT / "CHANGELOG.md").read_text(encoding="utf-8"),
        )


class EvalSuiteTests(unittest.TestCase):
    def test_every_case_has_a_prompt_and_a_grader(self):
        cases = sorted(p for p in (REPO_ROOT / "evals").iterdir() if p.is_dir() and p.name != "results")
        self.assertTrue(cases)
        for case in cases:
            self.assertTrue((case / "prompt.md").is_file(), case.name)
            self.assertTrue(list((case / "graders").glob("*.md")), case.name)

    def test_suite_covers_both_directions(self):
        names = [p.name for p in (REPO_ROOT / "evals").iterdir() if p.is_dir()]
        self.assertTrue(any(name.startswith("trigger-") for name in names))
        self.assertTrue(any(name.startswith("no-trigger-") for name in names))


if __name__ == "__main__":
    unittest.main()
