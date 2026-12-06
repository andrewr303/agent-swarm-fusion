"""Exercise formation dispatch against the real CLI with synthetic providers."""
from __future__ import annotations

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

from fusion_swarm import heavy, hive, metaloop
from fusion_swarm import adapter
from fusion_swarm.__main__ import main as swarm_main
from fusion_swarm.adapter import Reply
from fusion_swarm.contracts import TaskSpec
from fusion_swarm.swarmboard import Swarmboard


@unittest.skipUnless(shutil.which("swarmboard"), "Swarmboard CLI required")
class TestFormationSwarmboard(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="fusion-formation-board-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.database = self.root / "swarmboard.db"
        options = patch.dict(os.environ, {
            "FUSION_SWARMBOARD": "on",
            "FUSION_SWARMBOARD_COMMAND": shutil.which("swarmboard"),
            "SWARMBOARD_DB": str(self.database),
            "SWARMBOARD_MODE": "file",
        })
        options.start()
        self.addCleanup(options.stop)
        self.board = Swarmboard.discover()

    def test_heavy_roles_use_distinct_peers_and_settle(self):
        prompts = {}

        def dispatch(provider, prompt, **options):
            role = options.get("role")
            if role in {"research", "analysis", "alternatives", "verification"}:
                prompts[role] = prompt
            return Reply(provider, "Synthetic result", "returned", True)

        with patch.object(heavy, "dispatch", dispatch):
            result = heavy.run("Private task fixture", providers=["opencode"], aggregator="none")

        receipt = result["swarmboard"]
        roles = receipt["rounds"]["1"]
        self.assertEqual(len({seat["profile"] for seat in roles.values()}), 4)
        for role, seat in roles.items():
            self.assertIn(seat["profile"], prompts[role.lower()])
            self.assertIn(f'#{seat["task_id"]}', prompts[role.lower()])
            response = self.board.call(seat["profile"], "tasks", "get", seat["task_id"])
            self.assertEqual(response["message"]["task"]["state"], "completed")
            self.assertNotIn("Private task fixture", response["message"]["text"])

    def test_hive_children_exchange_a_direct_handoff(self):
        spec = {
            "name": "peer-fixture",
            "architect": {"provider": "fable", "model": "fable-5.1"},
            "captains": [
                {"id": "muse", "provider": "andrewcode", "model": "muse-spark-1.3",
                 "spawn": 2, "spawn_via": "andrewcode"},
            ],
            "cross_talk": True,
            "board": True,
            "communication": "open",
        }

        def spawn(identity, prompt, board_path, workdir, *, extra_env, **kwargs):
            profile = extra_env["SWARMBOARD_AGENT"]
            self.assertIn(f"Swarmboard profile: {profile}", prompt)
            if identity.id == "muse-1":
                peers = re.search(r"Permitted message recipients: (.+)", prompt)[1]
                recipient = next(p for p in peers.rstrip(".").split(", ") if p.endswith("-3"))
                self.board.call(profile, "dm", recipient.removeprefix("@"), "Fixture uses schema v2.")
            return {"agent_id": identity.id, "status": "returned"}

        with patch.object(hive, "_import_spawn", return_value=SimpleNamespace(spawn_andrewcode=spawn)):
            result = hive.run("Private Hive fixture", spec=spec, state_dir=str(self.root / "hive"))

        receipt = result["swarmboard"]
        child = receipt["seats"]["muse-2"]["profile"]
        notices = self.board.call(child, "inbox")["notifications"]
        self.assertTrue(any(notice["reason"] == "dm" for notice in notices), notices)
        for seat in receipt["seats"].values():
            task = self.board.call(seat["profile"], "tasks", "get", seat["task_id"])
            self.assertEqual(task["message"]["task"]["state"], "completed")

    def test_hive_preview_does_not_touch_swarmboard(self):
        result = hive.run("Preview", dry_run=True, state_dir=str(self.root / "hive"))
        self.assertNotIn("swarmboard", result)
        self.assertFalse(self.database.exists())

    def test_metaloop_dag_unblocks_the_board_task_after_validated_result(self):
        def task(task_id, dependencies):
            return TaskSpec(id=task_id, objective="Private fixture", category="test_implementation",
                            acceptance_criteria=["works"], preferred_tier="fast", approval_level="none",
                            dependencies=dependencies)

        parent = task("parent", [])
        child = task("child", ["parent"])
        tasks = [(child, "agy", ""), (parent, "agy", "")]
        seats = metaloop._worker_coordination(tasks, dependency_waves=metaloop.topological_waves([child, parent]))
        child_seat = seats["child"][1]
        parent_seat = seats["parent"][1]

        def status(seat):
            reply = self.board.call(seat.profile, "tasks", "get", seat.task_id)
            return reply["message"]["task"]["state"]

        self.assertEqual(status(child_seat), "waiting")

        def dispatch(provider, prompt, **options):
            self.assertIn(child_seat.profile, prompt)
            self.assertIn(parent_seat.profile, prompt)
            return Reply(provider, '{"status":"returned","summary":"ok","confidence":0.9}', "returned", True)

        result, failure = metaloop.dispatch_worker_task(
            parent, "agy", "", attempt=1, dispatch_fn=dispatch, coordination=seats["parent"],
        )
        self.assertEqual(failure, "")
        self.assertEqual(result.status, "returned")
        self.assertEqual(status(parent_seat), "completed")
        self.assertEqual(status(child_seat), "ready")

    def test_uncovered_python_cli_uses_independent_provider_seats(self):
        prompts = []

        def bash_call(args, timeout=None):
            prompts.append(Path(args[3]).read_text(encoding="utf-8"))
            Path(args[4]).write_text("Synthetic reply", encoding="utf-8")
            return 0, "", ""

        argv = ["bestof", "Private CLI fixture", "--provider", "opencode",
                "--samples", "1", "--no-record", "--json"]
        stdout = io.StringIO()
        with patch.object(adapter, "_selection_active", return_value=False), patch.object(adapter, "_bash", bash_call):
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(swarm_main(argv), 0)
            self.assertFalse(self.database.exists())
            self.assertNotIn("Swarmboard", prompts[0])
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(swarm_main(argv, live_cli=True), 0)

        receipt = json.loads(stdout.getvalue())["swarmboard"]
        seat, = receipt["seats"]
        self.assertIn(seat["profile"], prompts[1])
        self.assertIn("Permitted message recipients: lead only.", prompts[1])
        self.assertIn("Keep candidate content off Swarmboard.", prompts[1])
        thread = self.board.call(seat["profile"], "tasks", "get", seat["task_id"])
        self.assertEqual(thread["message"]["task"]["state"], "completed")

    @unittest.skipUnless(os.name == "posix" and shutil.which("bash"), "Requires Bash")
    def test_bash_huddle_passes_private_briefs_and_preserves_manifest(self):
        script_dir = self.root / "scripts"
        provider_dir = script_dir / "providers"
        provider_dir.mkdir(parents=True)
        shutil.copyfile(ROOT / "scripts/fusion.sh", script_dir / "fusion.sh")
        (self.root / "python").symlink_to(ROOT / "python", target_is_directory=True)
        source = (
            "set -eu\n"
            "grep -F 'Advise on APPROACH only' \"$1\" >/dev/null\n"
            "grep -F 'Permitted message recipients: lead only.' \"$1\" >/dev/null\n"
            "grep -F 'Keep candidate content off Swarmboard.' \"$1\" >/dev/null\n"
            "printf 'Synthetic answer\\n' > \"$2\"\n"
        )
        for provider in ["opencode", "copilot"]:
            (provider_dir / f"{provider}.sh").write_text(source, encoding="utf-8")
        task = self.root / "task.txt"
        task.write_text("Private huddle fixture", encoding="utf-8")
        out = self.root / "panel"
        result = subprocess.run(
            ["bash", str(script_dir / "fusion.sh"), "huddle", str(task), str(out), "opencode,copilot"],
            env={**os.environ, "FUSION_HOST": "codex", "FUSION_PYTHON": sys.executable},
            capture_output=True, text=True, check=True, timeout=30, creationflags=0,
        )
        expected = ["opencode", "copilot"]
        self.assertEqual([line.split(":")[0] for line in result.stdout.splitlines()], expected)
        manifest = (out / "manifest.txt").read_text(encoding="utf-8")
        self.assertEqual([line.split(":")[:2] for line in manifest.splitlines()],
                         [[provider, "returned"] for provider in expected])
        receipt = json.loads((out / "swarmboard.json").read_text(encoding="utf-8"))
        self.assertEqual(len(receipt["seats"]), 2)
        for seat in receipt["seats"]:
            thread = self.board.call(seat["profile"], "tasks", "get", seat["task_id"])
            self.assertEqual(thread["message"]["task"]["state"], "completed")
            self.assertNotIn("Private huddle fixture", thread["message"]["text"])


if __name__ == "__main__":
    unittest.main()
