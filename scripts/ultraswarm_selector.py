#!/usr/bin/env python3
"""Interactive model selector for Fusion UltraSwarm.

The script uses only the Python standard library. It discovers current models
from the local CLIs and writes the selections and task brief to the Fusion
state directory.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
import time
from pathlib import Path

# Live discovery is delegated to the shared fusion_swarm.discovery module
# (python/fusion_swarm/discovery.py), which generalizes this script's
# original probe ladder (models --json -> models -> --list-models -> --help
# parse -> curated fallback) to Fusion providers, adds a persisted
# cache, and Windows-safe subprocess handling. This keeps exactly one
# implementation of "what models does this CLI actually have right now".
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from fusion_swarm import discovery as _discovery, model_routing  # noqa: E402


STATE = Path(os.environ.get("FUSION_STATE_DIR", str(Path.home() / ".fusion"))) / "ultraswarm"

def discover(provider: str) -> tuple[list[str], str]:
    result = _discovery.discover(provider)
    source = result.get("source", "")
    models = result.get("models", []) if result.get("dispatchable") else []
    return models, source


def default_choice(provider: str) -> str:
    return model_routing.resolve(provider, role="reviewer", mode="ultraswarm").model


def choose(label: str, models: list[str], source: str) -> str:
    print()
    print(f"{label} models ({source})")
    print("-" * 72)
    for i, model in enumerate(models, 1):
        print(f"{i:>2}. {model}")
    while True:
        raw = input(f"Select {label} model by number, exact id, or default: ").strip()
        try:
            return resolve_choice(label, models, raw)
        except ValueError as exc:
            print(exc)


def write_outputs(opencode_model: str, copilot_model: str, task: str) -> Path:
    STATE.mkdir(parents=True, exist_ok=True)
    payload = {
        "created_at": int(time.time()),
        "agents": {
            "codex_host": {"model": "codex-host", "role": "orchestrator"},
            "codex_cli": {"model": "auto", "role": "reviewer", "optional": True},
            "grok": {"model": "auto", "role": "reviewer"},
            "opencode": {"model": opencode_model, "variant": "high"},
            "copilot": {"model": copilot_model},
        },
        "task": task,
    }
    sel = STATE / "last_selection.json"
    env = STATE / "last_selection.env"
    task_file = STATE / "last_task.txt"
    sel.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    task_file.write_text(task + "\n", encoding="utf-8")
    env.write_text(
        "\n".join(
            [
                f"export FUSION_OPENCODE_MODEL={shlex.quote(opencode_model)}",
                'export FUSION_OPENCODE_VARIANT="high"',
                f"export FUSION_COPILOT_MODEL={shlex.quote(copilot_model)}",
                f"export FUSION_ULTRASWARM_SELECTION={shlex.quote(str(sel))}",
                f"export FUSION_ULTRASWARM_TASK_FILE={shlex.quote(str(task_file))}",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return sel


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="UltraSwarm model selector (interactive or non-interactive)."
    )
    p.add_argument("--opencode", help="OpenCode model id or 1-based index or 'default'")
    p.add_argument("--copilot", help="Copilot model id or 1-based index or 'default'")
    p.add_argument("--task", help="Task/project description (skips prompt)")
    p.add_argument("--discover", action="store_true",
                   help="Print provider catalogs and automatic choices as JSON. No selection files.")
    p.add_argument("--non-interactive", action="store_true",
                   help="Force non-interactive mode (errors if required values missing).")
    return p.parse_args()


def resolve_choice(label: str, models: list[str], raw: str | None) -> str:
    raw = (raw or "default").strip()
    provider = label.lower()
    if raw.lower() in ("default", "d", ""):
        model = default_choice(provider)
        if not model:
            raise ValueError(f"{label} has no verified automatic choice. Enter an exact model id.")
        return model
    if raw.isdigit():
        index = int(raw)
        if not 1 <= index <= len(models):
            raise ValueError(f"{label} model number is out of range.")
        return models[index - 1]
    return next((model for model in models if model.casefold() == raw.casefold()), raw)


def main() -> int:
    args = parse_args()

    # Discovery-only mode (handy for the skill to present lists)
    if args.discover:
        oce, oce_src = discover("opencode")
        cop, cop_src = discover("copilot")
        print(json.dumps({
            "opencode": {"models": oce, "source": oce_src},
            "copilot": {"models": cop, "source": cop_src},
            "defaults": {
                "opencode": default_choice("opencode") or None,
                "copilot": default_choice("copilot") or None,
            }
        }, indent=2))
        return 0

    print("Fusion UltraSwarm setup")
    print("Fixed agents: codex-host=judge, optional codex seat=AndrewCode OAuth alias (restricted legacy dispatch blocked), grok uses its current provider catalog.")

    opencode_models, opencode_source = discover("opencode")
    copilot_models, copilot_source = discover("copilot")

    non_interactive = args.non_interactive or bool(args.opencode or args.copilot or args.task)

    if non_interactive:
        try:
            opencode_model = resolve_choice("OpenCode", opencode_models, args.opencode)
            copilot_model = resolve_choice("Copilot", copilot_models, args.copilot)
        except ValueError as exc:
            print(f"[ultraswarm] {exc}", file=sys.stderr)
            return 2
        task = (args.task or "").strip()
        if not task:
            print("[ultraswarm] --task is required in non-interactive mode", file=sys.stderr)
            return 2
    else:
        # Interactive (original behavior)
        opencode_model = choose("OpenCode", opencode_models, opencode_source)
        copilot_model = choose("Copilot", copilot_models, copilot_source)

        print()
        print("State the task/project for the five-agent council.")
        task = input("> ").strip()
        while not task:
            task = input("Task/project cannot be empty. Try again: ").strip()

    selection = write_outputs(opencode_model, copilot_model, task)
    env_file = selection.with_suffix(".env")

    print()
    print("UltraSwarm selection saved.")
    print(f"  OpenCode: {opencode_model}")
    print(f"  Copilot : {copilot_model}")
    print(f"Selection: {selection}")
    print(f"Env file : {env_file}")
    print()
    print("Next: ask Codex to use Fusion UltraSwarm (the task can be passed again or read from selection).")
    print(f'To use in shell:  source "{env_file}"')
    print()
    print("Council brief:")
    print(task)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
