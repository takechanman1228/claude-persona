"""Stand-in for the `claude` and `codex` CLIs, used by test_end_to_end.py.

It answers the way the real CLIs do (same flags, same output envelope) but
makes no model call: every answer is built from the JSON schema the engine
sent. That is deliberate. If the engine sends a schema whose valid answers its
own validator rejects, the run fails.

Usage: fake_cli.py <claude|codex> <the real CLI's arguments...>

Environment:
  FAKE_CLI_LOG   directory that receives one JSON record per call
  FAKE_CLI_MODE  ok (default) | preflight-fail | invalid-once |
                 adherence-fail-once | invalid-unless-named
  FAKE_CLI_VALID_NAMES  with invalid-unless-named: persona names, separated
                 by "|", whose answers are valid; everyone else's never are
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

CLAUDE_HELP = (
    "Usage: claude [options] [prompt]\n"
    "  -p, --print\n  --system-prompt <prompt>\n  --output-format <format>\n"
    "  --tools <tools...>\n  --no-session-persistence\n  --safe-mode\n"
    "  --json-schema <schema>\n  --fallback-model <model>\n  --effort <level>\n"
    "  --max-budget-usd <amount>\n  --model <model>\n"
)
CODEX_EXEC_HELP = (
    "Usage: codex exec [OPTIONS] [PROMPT]\n"
    "  --skip-git-repo-check\n  --ephemeral\n  --ignore-user-config\n  --json\n"
    "  --output-schema <FILE>\n  -o, --output-last-message <FILE>\n"
)
REPORT_MARKER = "FAKE-REPORT-BODY"
FAKE_MODEL_ID = "fake-model-1"


def option(argv: list[str], *names: str) -> str | None:
    for index, arg in enumerate(argv[:-1]):
        if arg in names:
            return argv[index + 1]
    return None


def value_for(schema: object, seed: int, key: str = "") -> object:
    """Return a value the given JSON schema accepts."""
    if not isinstance(schema, dict) or not schema:
        return f"A plain answer about {key or 'this'} that is long enough to read."
    if "anyOf" in schema:
        return value_for(schema["anyOf"][0], seed, key)
    if "enum" in schema:
        return schema["enum"][seed % len(schema["enum"])]
    kind = schema.get("type")
    if isinstance(kind, list):
        kind = next((k for k in kind if k != "null"), "string")
    if kind == "object":
        return {
            name: value_for(sub, seed, name)
            for name, sub in (schema.get("properties") or {}).items()
        }
    if kind == "array":
        count = min(2, schema.get("maxItems", 2))
        return [value_for(schema.get("items"), seed + i, f"{key} {i + 1}") for i in range(count)]
    if kind in ("integer", "number"):
        low = schema.get("minimum", 1)
        high = schema.get("maximum", low + 4)
        return low + seed % (high - low + 1)
    if kind == "boolean":
        return True
    if key == "emotion":
        return "mild frustration"
    return f"A plain answer about {key or 'this'} that is long enough to read."


def classify(prompt_text: str, has_schema: bool, wants_text: bool) -> str:
    if "connectivity preflight" in prompt_text:
        return "preflight"
    if "Evaluate this survey response against the persona profile" in prompt_text:
        return "adherence"
    if wants_text or not has_schema:
        return "report"
    return "persona"


def answer(kind: str, schema: dict | None, prompt_text: str, log_dir: Path | None) -> object:
    mode = os.environ.get("FAKE_CLI_MODE", "ok")
    if kind == "preflight":
        if mode == "preflight-fail":
            sys.stderr.write("Not logged in. Run the login command first.\n")
            sys.exit(1)
        return {"status": "ok", "check": "backend_preflight"}
    if kind == "adherence":
        if mode == "adherence-fail-once" and log_dir is not None:
            # First verdict for each persona is a fail, the second a pass.
            name = re.search(r'"name":\s*"([^"]+)"', prompt_text)
            key = hashlib.sha256((name.group(1) if name else "").encode("utf-8")).hexdigest()[:16]
            marker = log_dir / f"judged-{key}"
            if not marker.exists():
                marker.write_text("1", encoding="utf-8")
                return {
                    "overall_score": 3,
                    "issues": ["sounds unlike this person"],
                    "feedback_for_regeneration": "FAKE-FEEDBACK: answer in this person's own voice.",
                }
        return {"overall_score": 9, "issues": [], "feedback_for_regeneration": ""}
    if kind == "report":
        return f"# Synthetic findings\n\n{REPORT_MARKER}\n\n" + "Finding. " * 300
    if schema is None:
        sys.stderr.write("fake CLI: a persona call arrived without a JSON schema\n")
        sys.exit(1)
    seed = int(hashlib.sha256(prompt_text.encode("utf-8")).hexdigest(), 16)
    data = value_for(schema, seed)
    if mode == "invalid-once" and log_dir is not None:
        marker = log_dir / f"seen-{seed % 10**12}"
        if not marker.exists():
            marker.write_text("1", encoding="utf-8")
            data["responses"]["reasoning"] = ""  # the validator must refuse this
    if mode == "invalid-unless-named":
        valid_names = [n for n in os.environ.get("FAKE_CLI_VALID_NAMES", "").split("|") if n]
        if not any(name in prompt_text for name in valid_names):
            data["responses"]["reasoning"] = ""
    return data


def record(log_dir: Path | None, role: str, kind: str, argv: list[str], stdin_text: str) -> None:
    if log_dir is None:
        return
    entry = {
        "role": role,
        "kind": kind,
        "argv": argv,
        "stdin": stdin_text,
        "cwd_entries": sorted(os.listdir(".")),
    }
    path = log_dir / f"call-{os.getpid()}-{time.time_ns()}.json"
    path.write_text(json.dumps(entry, ensure_ascii=False), encoding="utf-8")


def run_claude(argv: list[str], log_dir: Path | None) -> None:
    if "--help" in argv:
        print(CLAUDE_HELP)
        return
    stdin_text = sys.stdin.read()
    system_prompt = option(argv, "--system-prompt") or ""
    raw_schema = option(argv, "--json-schema")
    schema = json.loads(raw_schema) if raw_schema else None
    kind = classify(system_prompt + "\n" + stdin_text, schema is not None, False)
    record(log_dir, "claude", kind, argv, stdin_text)
    result = answer(kind, schema, system_prompt + "\n" + stdin_text, log_dir)
    envelope = {
        "type": "result",
        "is_error": False,
        "result": result if isinstance(result, str) else "",
        "usage": {"input_tokens": 100, "output_tokens": 20},
        "total_cost_usd": 0.001,
        "modelUsage": {FAKE_MODEL_ID: {"inputTokens": 100, "outputTokens": 20}},
    }
    if not isinstance(result, str):
        envelope["structured_output"] = result
    print(json.dumps(envelope))


def run_codex(argv: list[str], log_dir: Path | None) -> None:
    if "--help" in argv:
        print(CODEX_EXEC_HELP)
        return
    stdin_text = sys.stdin.read()
    output_path = Path(option(argv, "-o", "--output-last-message") or "")
    schema_path = option(argv, "--output-schema")
    schema = json.loads(Path(schema_path).read_text(encoding="utf-8")) if schema_path else None
    kind = classify(stdin_text, schema is not None, output_path.suffix == ".txt")
    record(log_dir, "codex", kind, argv, stdin_text)
    result = answer(kind, schema, stdin_text, log_dir)
    output_path.write_text(
        result if isinstance(result, str) else json.dumps(result), encoding="utf-8"
    )
    if "--json" in argv:
        print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 100, "output_tokens": 20}}))


def main() -> None:
    role, argv = sys.argv[1], sys.argv[2:]
    log_dir = Path(os.environ["FAKE_CLI_LOG"]) if os.environ.get("FAKE_CLI_LOG") else None
    if role == "claude":
        run_claude(argv, log_dir)
    else:
        run_codex(argv, log_dir)


if __name__ == "__main__":
    main()
