"""Generate Codex skill entrypoints from the Fusion slash-command catalog."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
sys.path.insert(0, str(ROOT / "python"))
from fusion_swarm.modes_catalog import all_modes


def expected_files() -> dict[Path, str]:
    files = {}
    for command in all_modes():
        name = command["mode"]
        if name == "fusion":
            # The shared entrypoint already exposes $fusion:fusion.
            continue
        description = json.dumps(command["description"], ensure_ascii=False)
        skill = SKILLS / f"codex-{name}"
        files[skill / "SKILL.md"] = f"""---
name: {name}
description: {description}
disable-model-invocation: true
user-invocable: false
---

Read [the Fusion {name} command](../../commands/{name}.md) and follow its
instructions. Treat the text accompanying this skill invocation as `$ARGUMENTS`.

Resolve `FUSION_PLUGIN_ROOT` as the parent of `skills/` in this skill's path.
Load any skills named in the command from that same plugin's `skills/`
directory. Keep Codex as the host and preserve its selected model and effort.
Honor the command's preview, provider selection, and authorization requirements.
"""
        files[skill / "agents/openai.yaml"] = "policy:\n  allow_implicit_invocation: false\n"
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check without writing files.")
    args = parser.parse_args()
    files = expected_files()
    stale = set(SKILLS.glob("codex-*/SKILL.md")) - files.keys()
    for path in sorted(stale):
        print(f"Remove obsolete Codex entrypoint: {path.parent.relative_to(ROOT)}", file=sys.stderr)
    for path, content in files.items():
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                print(f"Outdated Codex entrypoint: {path.relative_to(ROOT)}", file=sys.stderr)
                stale.add(path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    return int(bool(stale))


if __name__ == "__main__":
    raise SystemExit(main())
