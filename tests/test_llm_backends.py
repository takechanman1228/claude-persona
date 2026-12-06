import importlib.util
import json
import unittest
from pathlib import Path
from unittest import mock


def load_module(module_name: str, relative_path: str):
    script_path = Path(__file__).resolve().parents[1] / relative_path
    spec = importlib.util.spec_from_file_location(module_name, script_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


llm_backends = load_module("llm_backends", "skills/persona/scripts/llm_backends.py")


class ResolveBackendTests(unittest.TestCase):
    def test_auto_prefers_codex_when_codex_runtime_marker_is_present(self):
        env = {"CODEX_THREAD_ID": "abc123"}
        with mock.patch.object(llm_backends, "backend_available", side_effect=lambda backend: backend == "codex-cli"):
            self.assertEqual(llm_backends.resolve_backend("auto", env=env), "codex-cli")

    def test_claude_gets_default_model_but_codex_does_not(self):
        self.assertEqual(llm_backends.resolve_model(None, "claude-cli"), "sonnet")
        self.assertIsNone(llm_backends.resolve_model(None, "codex-cli"))

    def test_report_backend_same_uses_simulation_backend(self):
        self.assertEqual(
            llm_backends.resolve_report_backend("same", "codex-cli"),
            "codex-cli",
        )

    def test_preview_command_shows_codex_structured_output_flags(self):
        preview = llm_backends.preview_command(
            "codex-cli",
            model="gpt-5",
            structured_output=True,
            capabilities=CODEX_ALL_CAPS,
        )
        self.assertIn("codex -a never -s read-only", preview)
        self.assertIn("--ignore-user-config", preview)
        self.assertIn("--output-schema /tmp/schema.json", preview)
        self.assertIn("-m gpt-5", preview)


CODEX_ALL_CAPS = {flag: True for flag in llm_backends.CODEX_CAPABILITY_FLAGS}
CODEX_NO_CAPS = {flag: False for flag in llm_backends.CODEX_CAPABILITY_FLAGS}

ALL_CAPS = {flag: True for flag in llm_backends.CLAUDE_CAPABILITY_FLAGS}
NO_CAPS = {flag: False for flag in llm_backends.CLAUDE_CAPABILITY_FLAGS}

NEW_CLI_HELP = """
Options:
  --json-schema <schema>     JSON Schema for structured output validation
  --safe-mode                Start with all customizations disabled
  --fallback-model <model>   Enable automatic fallback to specified model(s)
  --effort <level>           Effort level for the current session
  --max-budget-usd <amount>  Maximum dollar amount to spend on API calls
  --model <model>            Model for the current session
"""

OLD_CLI_HELP = """
Options:
  --output-format <format>   Output format
  --model <model>            Model for the current session
  --tools <tools...>         Specify the list of available tools
"""


class CapabilityDetectionTests(unittest.TestCase):
    def test_detects_all_flags_in_new_cli_help(self):
        caps = llm_backends.detect_claude_capabilities(help_text=NEW_CLI_HELP)
        self.assertEqual(caps, ALL_CAPS)

    def test_detects_no_optional_flags_in_old_cli_help(self):
        caps = llm_backends.detect_claude_capabilities(help_text=OLD_CLI_HELP)
        self.assertEqual(caps, NO_CAPS)


class ClaudeCommandBuilderTests(unittest.TestCase):
    def test_legacy_flags_are_always_present(self):
        cmd = llm_backends._build_claude_print_command(
            "sys", model="sonnet", capabilities=NO_CAPS,
        )
        self.assertEqual(
            cmd,
            [
                "claude", "-p",
                "--system-prompt", "sys",
                "--output-format", "json",
                "--tools", "",
                "--no-session-persistence",
                "--model", "sonnet",
            ],
        )

    def test_json_schema_flag_requires_schema_and_capability(self):
        schema = {"type": "object"}
        with_schema = llm_backends._build_claude_print_command(
            "sys", json_schema=schema, isolation=False, capabilities=ALL_CAPS,
        )
        self.assertIn("--json-schema", with_schema)
        self.assertIn('{"type": "object"}', with_schema)

        without_capability = llm_backends._build_claude_print_command(
            "sys", json_schema=schema, isolation=False, capabilities=NO_CAPS,
        )
        self.assertNotIn("--json-schema", without_capability)

        without_schema = llm_backends._build_claude_print_command(
            "sys", isolation=False, capabilities=ALL_CAPS,
        )
        self.assertNotIn("--json-schema", without_schema)

    def test_safe_mode_defaults_on_and_can_be_disabled(self):
        default_cmd = llm_backends._build_claude_print_command(
            "sys", capabilities=ALL_CAPS,
        )
        self.assertIn("--safe-mode", default_cmd)

        opted_out = llm_backends._build_claude_print_command(
            "sys", isolation=False, capabilities=ALL_CAPS,
        )
        self.assertNotIn("--safe-mode", opted_out)

        old_cli = llm_backends._build_claude_print_command(
            "sys", capabilities=NO_CAPS,
        )
        self.assertNotIn("--safe-mode", old_cli)

    def test_reliability_flags_are_emitted_when_set_and_supported(self):
        cmd = llm_backends._build_claude_print_command(
            "sys",
            model="fable",
            fallback_model="sonnet",
            effort="medium",
            max_budget_usd=0.5,
            capabilities=ALL_CAPS,
        )
        self.assertIn("--fallback-model", cmd)
        self.assertIn("sonnet", cmd)
        self.assertIn("--effort", cmd)
        self.assertIn("medium", cmd)
        self.assertIn("--max-budget-usd", cmd)
        self.assertIn("0.5", cmd)
        # Model stays the trailing pair.
        self.assertEqual(cmd[-2:], ["--model", "fable"])

        old_cli = llm_backends._build_claude_print_command(
            "sys",
            fallback_model="sonnet",
            effort="medium",
            max_budget_usd=0.5,
            capabilities=NO_CAPS,
        )
        self.assertNotIn("--fallback-model", old_cli)
        self.assertNotIn("--effort", old_cli)
        self.assertNotIn("--max-budget-usd", old_cli)

    def test_preview_command_shows_claude_isolation_and_schema(self):
        preview = llm_backends.preview_command(
            "claude-cli",
            model="sonnet",
            structured_output=True,
            capabilities=ALL_CAPS,
        )
        self.assertIn("--safe-mode", preview)
        self.assertIn("--json-schema", preview)
        self.assertIn("--model sonnet", preview)

        no_isolation = llm_backends.preview_command(
            "claude-cli",
            model="sonnet",
            structured_output=False,
            isolation=False,
            capabilities=ALL_CAPS,
        )
        self.assertNotIn("--safe-mode", no_isolation)
        self.assertNotIn("--json-schema", no_isolation)


# Trimmed from real `claude -p --output-format json` envelopes (CLI 2.1.173).
STRUCTURED_ENVELOPE = {
    "type": "result",
    "subtype": "success",
    "is_error": False,
    "num_turns": 2,
    "result": "",
    "structured_output": {"status": "ok"},
    "session_id": "b3f54c12",
    "total_cost_usd": 0.003173,
    "usage": {
        "input_tokens": 1901,
        "cache_creation_input_tokens": 14,
        "cache_read_input_tokens": 7,
        "output_tokens": 70,
    },
    "modelUsage": {
        "claude-haiku-4-5-20251001": {
            "inputTokens": 2348,
            "outputTokens": 83,
            "costUSD": 0.003173,
            "contextWindow": 200000,
        }
    },
}

TEXT_ENVELOPE = {
    "type": "result",
    "subtype": "success",
    "is_error": False,
    "num_turns": 1,
    "result": "```json\n{\"status\":\"ok\"}\n```",
    "session_id": "80c4e9a1",
    "total_cost_usd": 0.000979,
    "usage": {
        "input_tokens": 152,
        "cache_creation_input_tokens": 0,
        "cache_read_input_tokens": 0,
        "output_tokens": 63,
    },
    "modelUsage": {
        "claude-haiku-4-5-20251001": {
            "inputTokens": 599,
            "outputTokens": 76,
            "costUSD": 0.000979,
        }
    },
}


class ClaudeEnvelopeParsingTests(unittest.TestCase):
    def test_structured_output_envelope_prefers_structured_payload(self):
        import json

        envelope = llm_backends._parse_claude_envelope(
            json.dumps(STRUCTURED_ENVELOPE)
        )
        self.assertEqual(envelope["structured"], {"status": "ok"})
        self.assertEqual(envelope["text"], "")
        self.assertEqual(envelope["input_tokens"], 1901)
        self.assertEqual(envelope["output_tokens"], 70)
        self.assertEqual(envelope["cache_creation_input_tokens"], 14)
        self.assertEqual(envelope["cache_read_input_tokens"], 7)
        self.assertEqual(envelope["total_cost_usd"], 0.003173)
        self.assertEqual(
            list(envelope["model_usage"]), ["claude-haiku-4-5-20251001"]
        )

    def test_text_envelope_keeps_fenced_result_for_extraction(self):
        import json

        envelope = llm_backends._parse_claude_envelope(json.dumps(TEXT_ENVELOPE))
        self.assertIsNone(envelope["structured"])
        self.assertIn("```json", envelope["text"])
        self.assertEqual(
            llm_backends.extract_json_from_text(envelope["text"]),
            {"status": "ok"},
        )

    def test_error_envelope_raises_runtime_error(self):
        import json

        payload = dict(TEXT_ENVELOPE, is_error=True, result="usage limit reached")
        with self.assertRaises(RuntimeError) as ctx:
            llm_backends._parse_claude_envelope(json.dumps(payload))
        self.assertIn("usage limit reached", str(ctx.exception))

    def test_non_json_stdout_raises_runtime_error(self):
        with self.assertRaises(RuntimeError) as ctx:
            llm_backends._parse_claude_envelope("claude: command crashed")
        self.assertIn("non-JSON", str(ctx.exception))


class StrictSchemaTests(unittest.TestCase):
    def test_closes_open_objects_and_requires_every_property(self):
        schema = {
            "type": "object",
            "properties": {
                "responses": {
                    "type": "object",
                    "properties": {
                        "short_answer": {"type": "string", "minLength": 1},
                        "themes": {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["short_answer"],
                    "additionalProperties": True,
                }
            },
            "required": ["responses"],
            "additionalProperties": False,
        }

        strict = llm_backends.to_strict_schema(schema)

        responses = strict["properties"]["responses"]
        self.assertIs(responses["additionalProperties"], False)
        self.assertEqual(responses["required"], ["short_answer", "themes"])
        self.assertEqual(responses["properties"]["short_answer"]["minLength"], 1)

    def test_does_not_mutate_the_input_schema(self):
        schema = {
            "type": "object",
            "properties": {"a": {"type": "string"}, "b": {"type": "string"}},
            "required": ["a"],
            "additionalProperties": True,
        }

        llm_backends.to_strict_schema(schema)

        self.assertEqual(schema["required"], ["a"])
        self.assertIs(schema["additionalProperties"], True)

    def test_untyped_property_cannot_be_made_strict(self):
        schema = {
            "type": "object",
            "properties": {"reasoning": {}},
            "required": ["reasoning"],
        }
        self.assertIsNone(llm_backends.to_strict_schema(schema))

    def test_free_form_map_cannot_be_made_strict(self):
        schema = {
            "type": "object",
            "properties": {
                "intent_by_price": {
                    "type": "object",
                    "additionalProperties": {"type": "number"},
                }
            },
        }
        self.assertIsNone(llm_backends.to_strict_schema(schema))

    def test_object_without_properties_cannot_be_made_strict(self):
        # Closing it would only allow an empty object and drop every answer.
        self.assertIsNone(
            llm_backends.to_strict_schema({"type": "object", "properties": {}})
        )

    def test_any_of_branches_are_converted(self):
        schema = {
            "type": "object",
            "properties": {
                "reference": {
                    "anyOf": [
                        {"type": "number"},
                        {"type": "string", "enum": ["unsure"]},
                    ]
                }
            },
        }
        strict = llm_backends.to_strict_schema(schema)
        self.assertEqual(len(strict["properties"]["reference"]["anyOf"]), 2)


class BuildCodexCommandTests(unittest.TestCase):
    def build(self, **kwargs):
        kwargs.setdefault("capabilities", CODEX_ALL_CAPS)
        return llm_backends._build_codex_exec_command(
            kwargs.pop("model", None),
            Path("/tmp/out.json"),
            **kwargs,
        )

    def test_isolated_call_ignores_user_config_agents_md_and_skills(self):
        cmd = self.build()
        self.assertIn("--ignore-user-config", cmd)
        self.assertIn("skills.include_instructions=false", cmd)
        self.assertIn("project_doc_max_bytes=0", cmd)

    def test_isolation_off_keeps_user_context(self):
        cmd = self.build(isolation=False)
        self.assertNotIn("--ignore-user-config", cmd)
        self.assertNotIn("skills.include_instructions=false", cmd)
        self.assertNotIn("project_doc_max_bytes=0", cmd)

    def test_tools_are_disabled_regardless_of_isolation(self):
        for isolation in (True, False):
            cmd = self.build(isolation=isolation)
            for override in llm_backends.CODEX_NO_TOOLS_OVERRIDES:
                self.assertEqual(cmd[cmd.index(override) - 1], "-c")

    def test_no_tools_covers_more_than_the_shell(self):
        # Each of these stayed reachable when only the shell was disabled.
        for override in (
            "features.view_image=false",
            "features.apps=false",
            "agents.enabled=false",
            "features.code_mode_host=false",
            'web_search="disabled"',
            "mcp_servers={}",
        ):
            self.assertIn(override, llm_backends.CODEX_NO_TOOLS_OVERRIDES)

    def test_toml_string_keeps_non_ascii_paths_valid(self):
        quoted = llm_backends._toml_string('/tmp/日本語 \U0001F600/a"b')
        self.assertEqual(quoted, '"/tmp/日本語 \U0001F600/a\\"b"')
        self.assertNotIn("\\ud83d", quoted)

    def test_new_flags_are_dropped_on_older_cli(self):
        cmd = self.build(capabilities=CODEX_NO_CAPS)
        self.assertNotIn("--ignore-user-config", cmd)
        self.assertNotIn("--json", cmd)
        self.assertEqual(cmd[:5], ["codex", "-a", "never", "-s", "read-only"])
        self.assertEqual(cmd[-3:], ["-o", str(Path("/tmp/out.json")), "-"])

    def test_instructions_file_is_passed_as_toml_string(self):
        instructions_path = Path("/tmp/dir with space/instructions.md")
        cmd = self.build(instructions_path=instructions_path)
        # Written with the platform's own separators; on Windows those are
        # backslashes, which the TOML string has to escape.
        self.assertIn(
            f"model_instructions_file={json.dumps(str(instructions_path))}", cmd
        )

    def test_schema_model_and_effort_are_forwarded(self):
        cmd = self.build(
            model="gpt-6.2-sol",
            schema_path=Path("/tmp/schema.json"),
            effort="low",
        )
        self.assertEqual(cmd[cmd.index("-m") + 1], "gpt-6.2-sol")
        self.assertEqual(cmd[cmd.index("--output-schema") + 1], str(Path("/tmp/schema.json")))
        self.assertIn('model_reasoning_effort="low"', cmd)

    def test_effort_levels_codex_does_not_know_are_skipped(self):
        cmd = self.build(effort="max")
        self.assertFalse(any("model_reasoning_effort" in part for part in cmd))

    def test_capability_detection_reads_help_text(self):
        caps = llm_backends.detect_codex_capabilities(
            help_text="      --ignore-user-config\n      --json\n"
        )
        self.assertEqual(caps, CODEX_ALL_CAPS)
        self.assertEqual(
            llm_backends.detect_codex_capabilities(help_text="  -m, --model <MODEL>"),
            CODEX_NO_CAPS,
        )


class CodexOutputParsingTests(unittest.TestCase):
    def test_usage_is_summed_from_turn_completed_events(self):
        stdout = "\n".join(
            [
                '{"type":"thread.started","thread_id":"t1"}',
                '{"type":"turn.completed","usage":{"input_tokens":7000,'
                '"cached_input_tokens":120,"cache_write_input_tokens":30,'
                '"output_tokens":98}}',
                "not json",
                '{"type":"turn.completed","usage":{"input_tokens":10,"output_tokens":2}}',
            ]
        )
        usage = llm_backends._parse_codex_events(stdout)
        self.assertTrue(usage["usage_supported"])
        self.assertEqual(usage["input_tokens"], 7010)
        self.assertEqual(usage["output_tokens"], 100)
        self.assertEqual(usage["cache_read_input_tokens"], 120)
        self.assertEqual(usage["cache_creation_input_tokens"], 30)

    def test_usage_is_unsupported_without_events(self):
        usage = llm_backends._parse_codex_events("plain text output")
        self.assertFalse(usage["usage_supported"])
        self.assertEqual(usage["input_tokens"], 0)

    def test_error_detail_prefers_error_lines_over_the_echoed_prompt(self):
        stderr = "\n".join(
            ["OpenAI Codex v0.173.0", "user", "x" * 5000, "ERROR: Invalid schema"]
        )
        self.assertEqual(
            llm_backends._codex_error_detail("", stderr), "ERROR: Invalid schema"
        )

    def test_error_detail_falls_back_to_the_tail(self):
        detail = llm_backends._codex_error_detail("", "a" * 3000 + " boom")
        self.assertTrue(detail.endswith("boom"))
        self.assertLessEqual(len(detail), 1000)


if __name__ == "__main__":
    unittest.main()
