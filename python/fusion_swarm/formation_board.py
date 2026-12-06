"""Track provider seats and peer handoffs on the user's Swarmboard."""
from __future__ import annotations

import re
import sys
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from functools import wraps
from threading import Lock
from typing import Callable, TypeVar

from .swarmboard import Swarmboard, SwarmboardError, shell_command, worker_brief

_Reply = TypeVar("_Reply")

@dataclass(frozen=True)
class FormationSeat:
    profile: str
    task_id: str


class FormationBoard:
    def __init__(self, board: Swarmboard, run_id: str):
        self.board = board
        self.run_id = run_id
        self.lead = f"fusion-{run_id}-lead"
        self.general = f"swarms/{run_id}/general"
        self.work = f"swarms/{run_id}/work"

    @classmethod
    def open(cls, mode: str, run_id: str | None = None) -> FormationBoard | None:
        try:
            board = Swarmboard.discover()
            if board is None:
                return None
            run = cls(board, run_id or f"{mode}-{uuid.uuid4().hex[:8]}")
            run.board = board.pin(run.lead)
            run.board.ensure_channel(run.lead, run.general, "chat")
            run.board.ensure_channel(run.lead, run.work, "tasks")
            return run
        except SwarmboardError:
            print("Fusion could not prepare Swarmboard channels. Continuing with native coordination.", file=sys.stderr)
            return None

    def prepare(self, provider: str, seat_number: int, label: str, *, key: str,
                needs: tuple[str, ...] = ()) -> FormationSeat | None:
        prefix = re.sub(r"[^a-z0-9]", "", provider.lower()) or "agent"
        if not prefix[0].isalpha():
            prefix = f"a{prefix}"
        suffix = f"-{self.run_id}-{seat_number}"
        profile = prefix[:32 - len(suffix)] + suffix
        try:
            # Task metadata identifies a seat, without copying its user prompt or output.
            task_id = self.board.create_task(
                self.lead, self.work, key=f"fusion:{self.run_id}:{key}",
                text=label, assigned_profile=profile, needs=needs,
            )
            return FormationSeat(profile, task_id)
        except SwarmboardError:
            print(f"Fusion could not create a Swarmboard task for {profile}.", file=sys.stderr)
            return None

    def brief(self, seat: FormationSeat, peers: list[FormationSeat], *, scoped: bool = False) -> str:
        brief = worker_brief(
            seat.profile, self.lead, [peer.profile for peer in peers if peer != seat],
            channel="" if scoped else self.general,
            board_command=self.board.argv, board_options=self.board.options(),
        )
        if scoped:
            brief += "\nThis formation restricts peer traffic to the listed seats. Use direct messages or their task threads. Keep scoped findings out of general room posts.\n"
        return brief + (
            f"\nSwarmboard task #{seat.task_id}. Read it and log actionable dependencies, corrections "
            "and verification evidence at useful milestones. The runtime claims it on dispatch. "
            "Renew its lease before expiry if needed. "
            "Keep proposal-mode work read-only. If the board is unavailable inside your sandbox, "
            "return the handoff for the lead to relay. The runtime settles the task after dispatch.\n"
        )

    def claim(self, seat: FormationSeat) -> None:
        try:
            self.board.call(seat.profile, "tasks", "claim", seat.task_id, "--lease", "30m")
        except SwarmboardError:
            print(f"Fusion could not claim Swarmboard task {seat.task_id}.", file=sys.stderr)

    def invoke(self, seat: FormationSeat, peers: list[FormationSeat], prompt: str,
               run: Callable[[str], _Reply], *, scoped: bool = False) -> _Reply:
        self.claim(seat)
        status = "error"
        try:
            reply = run(prompt + "\n\n" + self.brief(seat, peers, scoped=scoped))
            status = getattr(reply, "status", "error")
            return reply
        finally:
            self.settle(seat, status)

    def settle(self, seat: FormationSeat, status: str) -> None:
        # Publish only execution status. Provider output and validation remain in Fusion.
        try:
            thread = self.board.call(seat.profile, "tasks", "get", seat.task_id)
            task = thread.get("message", {}).get("task") or {}
            if not isinstance(task, dict) or task.get("state") != "claimed":
                return
            action = "complete" if status == "returned" else "fail"
            note = "Provider returned its response to Fusion." if action == "complete" else f"Fusion dispatch status: {status}."
            self.board.call(seat.profile, "tasks", action, seat.task_id, note)
        except SwarmboardError:
            print(f"Fusion could not settle Swarmboard task {seat.task_id}.", file=sys.stderr)

    def skip(self, seat: FormationSeat) -> None:
        try:
            self.board.call(self.lead, "tasks", "cancel", seat.task_id,
                            "Fusion skipped this seat because its dependency failed.")
        except SwarmboardError:
            print(f"Fusion could not cancel Swarmboard task {seat.task_id}.", file=sys.stderr)


class ProviderCoordination:
    """Lazily open one run board and assign each actual provider call its own seat."""

    def __init__(self, mode: str, *, independent: bool):
        self.mode = mode
        self.independent = independent
        self._lock = Lock()
        self._opened = False
        self.board: FormationBoard | None = None
        self._seats: dict[int, FormationSeat] = {}
        self._next_index = 1

    def start(self, provider: str, index: int | None = None) -> tuple[FormationSeat | None, str]:
        with self._lock:
            if not self._opened:
                self.board = FormationBoard.open(self.mode.replace("_", "-")[:10])
                self._opened = True
            run = self.board
            if index is None:
                index = self._next_index
                self._next_index += 1
        if run is None:
            return None, ""
        seat = run.prepare(provider, index, f"Fusion {self.mode} call {index}", key=f"call-{index}")
        if seat is None:
            return None, ""
        with self._lock:
            self._seats[index] = seat
            peers = [] if self.independent else list(self._seats.values())
        run.claim(seat)
        brief = run.brief(seat, peers, scoped=self.independent)
        if self.independent:
            brief += ("\nKeep proposals and judgments inside Fusion. Contact only the lead "
                      "with operational questions. Keep candidate content off Swarmboard.")
        else:
            command = shell_command((*run.board.argv, *run.board.options()))
            brief += (f"\nUse `{command} tasks list {run.work} --as {seat.profile}` to find peers "
                      "that joined after dispatch. Exchange scope questions and verification handoffs "
                      "directly with run peers. Submit the formation's output through Fusion for validation.")
        return seat, brief

    def settle(self, seat: FormationSeat, status: str) -> None:
        if self.board is not None:
            self.board.settle(seat, status)

    def receipt(self) -> dict | None:
        with self._lock:
            if self.board is None:
                return None
            return {"work": self.board.work, "channel": self.board.general, "lead": self.board.lead,
                    "seats": [{"profile": seat.profile, "task_id": seat.task_id}
                              for _, seat in sorted(self._seats.items())]}


# CLI invocations own one scope across their executor threads. A direct library
# call outside the CLI scope retains its existing transport.
_cli_coordination: ProviderCoordination | None = None


@contextmanager
def provider_scope(coordination: ProviderCoordination | None):
    global _cli_coordination
    previous = _cli_coordination
    _cli_coordination = coordination
    try:
        yield
    finally:
        _cli_coordination = previous


def invoke_provider(provider: str, prompt: str, run: Callable[[str], _Reply]) -> _Reply:
    coordination = _cli_coordination
    if coordination is None or not isinstance(provider, str) or not isinstance(prompt, str):
        return run(prompt)
    seat, brief = coordination.start(provider)
    status = "error"
    try:
        reply = run(prompt + "\n\n" + brief if brief else prompt)
        status = reply.get("status", "error") if isinstance(reply, dict) else getattr(reply, "status", "error")
        return reply
    finally:
        if seat:
            coordination.settle(seat, status)


def coordinated_provider(dispatch):
    @wraps(dispatch)
    def call(provider, prompt, *args, **kwargs):
        return invoke_provider(provider, prompt, lambda body: dispatch(provider, body, *args, **kwargs))
    return call
