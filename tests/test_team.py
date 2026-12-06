"""Executable schedules and native handoffs, independent of prompt phrasing."""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from fusion_swarm import adapter, team
from fusion_swarm.board import BoardError, HiveBoard
from fusion_swarm.mcp_server import CoordinationServer
from fusion_swarm.swarmboard import Swarmboard


class TeamTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.spec = {"run_id": "test-team", "task": "build and verify", "workspace": str(self.root),
                     "roster": [{"id": "lead", "provider": "native", "model": "selected-lead", "role": "lead"},
                                {"id": "first", "provider": "native", "model": "selected-worker", "role": "worker"},
                                {"id": "second", "provider": "native", "model": "selected-reviewer", "role": "reviewer"}],
                     "jobs": [{"id": "a", "goal": "produce A", "assigned_to": "first", "writes": ["a.py"], "success_criteria": ["A exists"]},
                              {"id": "b", "goal": "produce B", "assigned_to": "second", "writes": ["b.py"], "success_criteria": ["B exists"]}]}

    def tearDown(self):
        self.tmp.cleanup()

    def test_all_forms_compile_to_valid_schedules(self):
        for form in team.FORM_DETAILS:
            with self.subTest(form=form):
                spec = copy.deepcopy(self.spec)
                if form == "diamond":
                    spec["jobs"].append({**spec["jobs"][0], "id": "c", "writes": ["c.py"]})
                if form == "council":
                    spec["jobs"][0]["writes"] = []
                plan = team.compile_spec(spec, form=form)
                scheduled = [task_id for wave in plan["waves"] for task_id in wave]
                self.assertEqual(set(scheduled), {b["id"] for b in plan["jobs"]})
                self.assertEqual(plan["roster"], spec["roster"])

    def test_pipeline_serializes_jobs_and_map_reduce_joins_all_maps(self):
        self.assertEqual(team.compile_spec(self.spec, form="pipeline")["waves"], [["a"], ["b"]])
        spec = copy.deepcopy(self.spec)
        spec["jobs"].append({**spec["jobs"][0], "id": "merge", "writes": ["merged.py"]})
        plan = team.compile_spec(spec, form="map-reduce")
        self.assertEqual(plan["waves"], [["a", "b"], ["merge"]])
        self.assertEqual(plan["jobs"][-1]["dependencies"], ["a", "b"])

    def test_ring_is_unrolled_without_a_cycle(self):
        spec = {**self.spec, "rounds": 2}
        plan = team.compile_spec(spec, form="ring")
        self.assertEqual(plan["waves"], [["a"], ["b"], ["a.r2"], ["b.r2"]])

    def test_leadership_and_topology_can_be_combined_without_changing_models(self):
        plan = team.compile_spec(self.spec, form="mesh", leadership="idiot-boss")
        self.assertEqual(plan["waves"], [["a", "b"]])
        self.assertEqual(plan["leadership"], "idiot-boss")
        self.assertEqual(plan["coordination_peers"]["first"], ["lead", "second"])
        self.assertEqual(plan["roster"], self.spec["roster"])

    def test_dependency_handoffs_connect_only_adjacent_owners(self):
        spec = copy.deepcopy(self.spec)
        spec["roster"].append({"id": "third", "model": "m", "provider": "native"})
        spec["jobs"].append({**spec["jobs"][0], "id": "c", "assigned_to": "third", "writes": ["c.py"]})
        spec["strategy"] = {"communication": "dependency-handoff"}
        plan = team.compile_spec(spec, form="pipeline")
        self.assertEqual(plan["coordination_peers"], {
            "first": ["lead", "second"], "second": ["lead", "first", "third"], "third": ["lead", "second"]})
        spec["jobs"][0]["writes"] = []
        spec["jobs"][1]["writes"] = []
        with self.assertRaisesRegex(BoardError, "privacy"):
            team.compile_spec(spec, form="council")

    def test_swarmboard_packets_identify_only_allowed_peers(self):
        for host in ("codex", "claude"):
            with self.subTest(host=host), patch("fusion_swarm.team.detect_host", return_value=host):
                plan = team.compile_spec(self.spec, form="mesh")
                path = str(self.root / (host + ".sqlite"))
                prepared = team.prepare(plan, path)
                addresses = prepared["swarmboard_profiles"]
                self.assertEqual(len(set(addresses.values())), 3)
                self.assertRegex(addresses["first"], "^" + host + r"-[0-9a-f]{12}-2$")
                self.assertIn("second=@" + addresses["second"], prepared["worker_packets"]["a"])
                with patch("fusion_swarm.team.detect_host", return_value="unknown"):
                    self.assertEqual(team.prepare(plan, path)["swarmboard_profiles"], addresses)
                with HiveBoard(path) as board:
                    board.create_run("lead", plan["run_id"], host, {
                        "host": host, "source": "live-runtime", "models": plan["allowed_models"],
                        "operations": ["dispatch"], "explicitly_requested": True})
                    packet = board.dispatch_actions("lead", plan["run_id"])[0]
                    self.assertEqual(packet["swarmboard_profile"], addresses["first"])
                    self.assertEqual(packet["swarmboard_lead"], addresses["lead"])
                    self.assertEqual(packet["prompt"], prepared["worker_packets"]["a"])

    @unittest.skipUnless(shutil.which("swarmboard"), "Swarmboard CLI is optional")
    def test_mesh_worker_addresses_exchange_a_handoff_on_swarmboard(self):
        packet = team.prepare(team.compile_spec(self.spec, form="mesh"), str(self.root / "fusion.sqlite"))
        profiles = packet["swarmboard_profiles"]
        options = ["--db", str(self.root / "peers.sqlite"), "--mode", "file", "--json"]
        def board(seat, *args):
            result = subprocess.run(["swarmboard", *args, "--as", profiles[seat], *options],
                                    capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        board("first", "dm", profiles["second"], "Task a: parser accepts v2")
        received = board("second", "inbox")
        self.assertTrue(any(dm["peer"] == profiles["first"] and "parser accepts v2" in dm["lastExcerpt"]
                            for dm in received["unreadDms"]))
        board("second", "dm", profiles["first"], "Task b: fixture updated")
        self.assertTrue(any("fixture updated" in n["excerpt"] for n in board("first", "inbox")["notifications"]))

    @unittest.skipUnless(shutil.which("swarmboard"), "Swarmboard CLI is optional")
    def test_native_dispatch_publishes_swarmboard_dag_and_peer_handoff(self):
        workspace = self.root / "workspace"
        workspace.mkdir()
        db = str(self.root / "fusion.sqlite")
        shared = self.root / "swarmboard.sqlite"
        spec = {**self.spec, "workspace": str(workspace),
                "strategy": {"communication": "dependency-handoff"}}
        plan = team.compile_spec(spec, form="pipeline")
        prepared = team.prepare(plan, db)
        profiles = prepared["swarmboard_profiles"]
        with patch.dict(os.environ, {
            "SWARMBOARD_DB": str(shared), "SWARMBOARD_MODE": "file", "FUSION_SWARMBOARD": "on",
            "FUSION_SWARMBOARD_COMMAND": shutil.which("swarmboard"), "XDG_STATE_HOME": str(self.root / "state"),
        }):
            self.assertFalse(shared.exists())
            engine = Swarmboard.discover()
            with HiveBoard(db) as board:
                board.create_run("lead", plan["run_id"], "codex", {
                    "host": "codex", "source": "live-runtime", "models": plan["allowed_models"],
                    "operations": ["dispatch"],
                })
                server = CoordinationServer(db)
                self.addCleanup(server.close)
                first, = server.call("dispatch_actions", {"agent_id": "lead", "run_id": plan["run_id"]})
                route = first["swarmboard"]
                self.assertEqual(route["status"], "ready", route)
                self.assertIn("Swarmboard task #" + route["task_id"], first["prompt"])
                self.assertIn("@" + profiles["second"], first["prompt"])
                first_id = route["task_id"]
                listed = engine.call(profiles["lead"], "tasks", "list", route["work"], "--state", "all")
                before = [entry["message"] for entry in listed["tasks"]]
                self.assertEqual(len(before), 2)
                dependent, = [task for task in before if task["id"] != first_id]
                self.assertEqual(dependent["task"]["state"], "waiting")
                self.assertEqual(dependent["task"]["needs"], [first_id])
                engine.call(profiles["first"], "tasks", "claim", first_id)
                engine.call(profiles["first"], "dm", profiles["second"], "Use parser fixture v2")
                inbox = engine.call(profiles["second"], "inbox")
                self.assertTrue(any("parser fixture v2" in item["excerpt"] for item in inbox["notifications"]))
                engine.call(profiles["second"], "dm", profiles["first"], "Confirmed fixture version")
                inbox = engine.call(profiles["first"], "inbox")
                self.assertTrue(any("Confirmed fixture version" in item["excerpt"] for item in inbox["notifications"]))
                engine.call(profiles["first"], "tasks", "complete", first_id, "Confirmed fixture version")
                self.assertEqual(board.dispatch_actions("lead", plan["run_id"], swarmboard=True), [first])
                ticket_id = first["ticket_id"]
                claim = board.claim_dispatch("lead", ticket_id, "test-controller")
                board.observe_runtime("lead", ticket_id, claim["claim_token"], claim["version"],
                                      "test-native-handle", first["model"], "stopped", "fixture:finished")
                board.submit_runtime_result("lead", ticket_id, {"task_id": "a", "attempt": 1,
                                            "status": "complete", "summary": "A verified", "changed_paths": []})
                self.assertEqual(board.dispatch_actions("lead", plan["run_id"], swarmboard=True), [])
                board.review_task("lead", "a", 1, "accept", "Inspected artifact")
            with HiveBoard(db) as board:
                second = next(packet for packet in board.dispatch_actions("lead", plan["run_id"], swarmboard=True)
                              if packet["task_id"] == "b")
                self.assertEqual(second["swarmboard"]["task_id"], dependent["id"])
                self.assertEqual(second["swarmboard"]["board_id"], route["board_id"])

    def test_unscheduled_writers_cannot_share_a_scope_even_if_same_model_or_agent(self):
        spec = copy.deepcopy(self.spec)
        spec["jobs"][1]["writes"] = ["a.py"]
        for form in ("fan-out", "mesh", "blackboard"):
            with self.assertRaises(BoardError):
                team.compile_spec(spec, form=form)
        plan = team.compile_spec(spec, form="pipeline")
        self.assertEqual(plan["waves"], [["a"], ["b"]])

    def test_unknown_seats_models_and_claude_adapter_are_not_substituted(self):
        for mutation in (lambda s: s["jobs"][0].update(assigned_to="missing"),
                         lambda s: s.update(allowed_models=["selected-lead"]),
                         lambda s: s["roster"][1].update(provider="fable")):
            spec = copy.deepcopy(self.spec)
            mutation(spec)
            with self.assertRaises(BoardError):
                team.compile_spec(spec)

    def test_cycles_unknown_fields_and_empty_success_criteria_are_errors(self):
        for mutation in (lambda s: s["jobs"][0].update(dependencies=["b"]) or s["jobs"][1].update(dependencies=["a"]),
                         lambda s: s.update(invented=True),
                         lambda s: s.update(form=[]),
                         lambda s: s["jobs"][0].update(success_criteria=[])):
            spec = copy.deepcopy(self.spec)
            mutation(spec)
            with self.assertRaises(BoardError):
                team.compile_spec(spec)

    def test_prepare_is_idempotent_and_preserves_progress_on_restart(self):
        plan = team.compile_spec(self.spec, form="pipeline")
        db = str(self.root / "board.sqlite")
        first = team.prepare(plan, db)
        self.assertEqual(first["ready"], ["a"])
        with HiveBoard(db) as board:
            board.start_task("first", "a")
            board.submit_task("first", {"task_id": "a", "attempt": 1, "status": "complete", "summary": "A built", "changed_paths": ["a.py"]})
            board.review_task("lead", "a", 1, "accept", "inspected A")
            before = board.stats()["messages"]
        second = team.prepare(plan, db)
        self.assertEqual(second["ready"], ["b"])
        with HiveBoard(db) as board:
            self.assertEqual(board.stats()["messages"], before)
            self.assertEqual(board.tasks("a")[0]["state"], "accepted")

    def test_a_different_run_cannot_reuse_a_board(self):
        db = str(self.root / "board.sqlite")
        team.prepare(team.compile_spec(self.spec), db)
        spec = {**self.spec, "run_id": "different"}
        with self.assertRaises(BoardError):
            team.prepare(team.compile_spec(spec), db)

    def test_prepare_is_atomic_when_a_handoff_fails(self):
        db = str(self.root / "board.sqlite")
        with patch.object(HiveBoard, "create_task", side_effect=BoardError("handoff rejected")):
            with self.assertRaises(BoardError):
                team.prepare(team.compile_spec(self.spec), db)
        with HiveBoard(db) as board:
            self.assertEqual(board.agents(), [])
            self.assertEqual(board.tasks(), [])
            self.assertFalse(board.context_get("fusion", "team-plan")["found"])

    def test_cli_plan_has_no_model_calls_or_board_mutation(self):
        path = self.root / "spec.json"
        path.write_text(json.dumps(self.spec), encoding="utf-8")
        db = self.root / "not-created.sqlite"
        result = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "fusion.py"),
                                 "sidekick", "--spec", str(path), "--board-db", str(db), "--json"],
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(json.loads(result.stdout)["prepared"])
        self.assertFalse(db.exists())

    def test_failed_provider_detection_does_not_invent_available_workers(self):
        with patch.object(adapter, "_bash", side_effect=OSError("no detector")):
            self.assertEqual(adapter.available(), [])
        with patch.object(adapter, "dispatch") as dispatch:
            self.assertEqual(adapter.panel("task", providers=[]), [])
            dispatch.assert_not_called()

    def test_native_launcher_emits_utf8_even_with_an_ascii_parent_pipe(self):
        path = self.root / "unicode.json"
        path.write_text(json.dumps({**self.spec, "task": "Réparer le café"}), encoding="utf-8")
        result = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve().parents[1] / "fusion.py"),
            "team", "--spec", str(path), "--json"], capture_output=True, text=True, encoding="utf-8",
            timeout=10, env={**os.environ, "PYTHONIOENCODING": "ascii"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["task"], "Réparer le café")


if __name__ == "__main__":
    unittest.main()
