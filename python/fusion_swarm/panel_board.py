"""Attach independent Agent Board seats to the Bash panel and huddle commands."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from .formation_board import FormationBoard, FormationSeat, ProviderCoordination
from .swarmboard import Swarmboard


def prepare(mode: str, prompt: Path, staging: Path, providers: list[str]) -> None:
    body = prompt.read_bytes()
    coordination = ProviderCoordination(mode, independent=True)
    seats = {}
    for index, provider in enumerate(dict.fromkeys(providers), 1):
        if not re.fullmatch(r"[a-z][a-z0-9-]*", provider):
            continue
        seat, brief = coordination.start(provider, index)
        if not seat:
            continue
        seats[provider] = {"profile": seat.profile, "task_id": seat.task_id}
        (staging / f"{provider}.prompt").write_bytes(body + b"\n\n" + brief.encode("utf-8"))

    if seats and coordination.board:
        board = coordination.board
        state = {"run_id": board.run_id, "argv": board.board.argv, "options": board.board.options(),
                 "seats": seats, "receipt": coordination.receipt()}
        (staging / "state.json").write_text(json.dumps(state), encoding="utf-8")


def settle(staging: Path, out: Path) -> None:
    state_file = staging / "state.json"
    if not state_file.is_file():
        return
    state = json.loads(state_file.read_text(encoding="utf-8"))
    board = FormationBoard(Swarmboard(tuple(state["argv"]), tuple(state["options"])), state["run_id"])
    statuses = {}
    for line in (out / "manifest.txt").read_text(encoding="utf-8").splitlines():
        provider, _, rest = line.partition(":")
        statuses[provider] = rest.partition(":")[0]
    for provider, seat in state["seats"].items():
        board.settle(FormationSeat(**seat), statuses.get(provider, "error"))
    (out / "swarmboard.json").write_text(json.dumps(state["receipt"], indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    start = sub.add_parser("prepare")
    start.add_argument("mode", choices=("panel", "huddle"))
    start.add_argument("prompt", type=Path)
    start.add_argument("staging", type=Path)
    start.add_argument("providers", nargs="+")
    finish = sub.add_parser("settle")
    finish.add_argument("staging", type=Path)
    finish.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.mode, args.prompt, args.staging, args.providers)
    else:
        settle(args.staging, args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
