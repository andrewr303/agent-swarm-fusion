"""Launch a native interactive Antigravity command with a run-scoped Swarmboard brief."""
import argparse
import re
import secrets
import shutil
import subprocess
import sys

from .swarmboard import Swarmboard, SwarmboardError, shell_command

MODE_BRIEFS = {
    "swarm": (
        "Use the native swarm board to dispatch named workers with non-overlapping ownership. "
        "Pair each native worker name with its Swarmboard address in its public brief. "
        "Route peer questions to the worker who owns the interface. Have the verifier "
        "send failures and reproducing commands directly to the implementer."
    ),
    "teamwork": (
        "Begin with the native interactive scoping interview. Wait for the human to approve "
        "the brief before dispatching work or publishing its contents. Sentinel and the "
        "Project Orchestrator carry the approved milestones through the native verification gates. "
        "Include the task IDs and outstanding dependencies in each successor handoff."
    ),
    "boost": (
        "Use the native implementation or investigation pipeline and its improvement rounds. "
        "Preserve independent reasoning: in blind phases keep draft proposals, hypotheses and "
        "conclusions out of shared channels and worker inboxes until independent work is submitted. "
        "Then exchange concrete counterexamples, corrections and test evidence; the orchestrator "
        "spot-checks the final result."
    ),
}


def build_prompt(mode, run_id, task, board_cli="swarmboard"):
    if board_cli is None:
        return f"/{mode} {task}\n\nUse Antigravity's native coordination for worker handoffs."
    route = f"swarms/{run_id}"
    lead = f"agy-{run_id}-lead"
    return f"""/{mode} {task}

Swarmboard coordination for this run:
{MODE_BRIEFS[mode]}
The native Antigravity session owns dispatch, approvals and completion. Use Swarmboard
to share actionable dependencies and outcomes across harnesses. Lead profile: {lead}.
Assign each actual worker a distinct numbered profile (agy-{run_id}-1, agy-{run_id}-2, etc.).
Pass its profile, board task ID, peer addresses and ~/.agents/skills/swarmboard/SKILL.md in its brief.
Use an identity-matched MCP connection or `{board_cli}` with explicit --as PROFILE.
Queue one task per work item in {route}/work with label run={run_id}.
Workers claim their tasks, check their inbox on entry and between milestones, and use the task
thread for ownership, questions, changed interfaces, blockers, evidence and acknowledged handoffs.
Mention the affected peer as soon as another worker can act. Use {route}/general for cross-task
coordination in your own concise voice. Wait on mentions when idle. Complete each task with a
verification result. Keep independent proposals private until their reveal stage in any mode.
If board access is unavailable, continue on the native coordination surface and report the gap."""


def prepare_channels(board, run_id):
    for name, kind in (("general", "chat"), ("work", "tasks")):
        board.ensure_channel(f"agy-{run_id}-lead", f"swarms/{run_id}/{name}", kind)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="fusion antigravity")
    parser.add_argument("mode", choices=MODE_BRIEFS)
    parser.add_argument("task", help="Quoted task or goal for the native command")
    parser.add_argument("--run-id", help="Reuse a run namespace (1–18 lowercase letters, digits or dashes)")
    parser.add_argument("--preview", action="store_true", help="Print the brief without running any processes")
    args = parser.parse_args(argv)
    run_id = secrets.token_hex(6) if args.run_id is None else args.run_id
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,17}", run_id):
        parser.error("--run-id must start with a lowercase letter or digit and be 1–18 lowercase letters, digits or dashes")
    if not args.task.strip():
        parser.error("task must contain text")
    prompt = build_prompt(args.mode, run_id, args.task.strip())
    if args.preview:
        print(prompt)
        return 0
    agy = shutil.which("agy")
    if not agy:
        print("Native Antigravity CLI (agy) is unavailable on PATH.", file=sys.stderr)
        return 127
    board_cli = None
    try:
        board = Swarmboard.discover()
        if board:
            board = board.pin(f"agy-{run_id}-lead")
            prepare_channels(board, run_id)
            board_cli = shell_command((*board.argv, *board.options()))
    except SwarmboardError as error:
        print(f"Could not prepare Swarmboard channels: {error}. Continuing in Antigravity.", file=sys.stderr)
    prompt = build_prompt(args.mode, run_id, args.task.strip(), board_cli)
    try:
        status = subprocess.run([agy, "--prompt-interactive", prompt], creationflags=0).returncode
        return 128 - status if status < 0 else status
    except OSError as error:
        print(f"Could not start Antigravity: {error.strerror or type(error).__name__}", file=sys.stderr)
        return 126
