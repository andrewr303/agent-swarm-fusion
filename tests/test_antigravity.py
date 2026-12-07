"""Offline checks for the native slash-command handoff."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
LAUNCH = [sys.executable, str(ROOT / "fusion.py"), "antigravity"]


class AntigravityTests(unittest.TestCase):
    def test_preview_modes_without_executables_or_board(self):
        for mode, marker in (("swarm", "verifier"), ("teamwork", "scoping interview"),
                             ("boost", "independent work")):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as temp:
                db = Path(temp, "board.db")
                proc = subprocess.run(
                    [*LAUNCH, mode, "--run-id", "trial", "--preview", "check the parser"],
                    env={**os.environ, "PATH": "", "SWARMBOARD_DB": str(db)},
                    capture_output=True, text=True, check=True,
                )
                self.assertTrue(proc.stdout.startswith(f"/{mode} check the parser"))
                for term in (marker, "agy-trial-lead", "agy-trial-1", "swarms/trial/work"):
                    self.assertIn(term, proc.stdout)
                self.assertFalse(db.exists())

    def test_invalid_names_are_rejected_before_launch(self):
        for name in ("", "../unsafe", "two words", "a" * 19):
            result = subprocess.run([*LAUNCH, "boost", "ask", "--run-id", name, "--preview"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)

    @unittest.skipUnless(os.name == "posix" and shutil.which("swarmboard"),
                         "Requires POSIX executable fixture and Swarmboard CLI")
    def test_real_channels_and_stub_interactive_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            cwd = Path(temp)
            stub = cwd / "agy"
            stub.write_text(
                f"#!{sys.executable}\nimport json, pathlib, sys\n"
                "pathlib.Path('argv.json').write_text(json.dumps(sys.argv[1:]))\n"
                "sys.exit(7)\n", encoding="utf-8")
            stub.chmod(0o755)
            env = {k: v for k, v in os.environ.items() if not k.startswith("SWARMBOARD_")}
            env.update(PATH=temp + os.pathsep + env["PATH"], SWARMBOARD_DB=str(cwd / "board.db"),
                       SWARMBOARD_MODE="file", FUSION_SWARMBOARD="on",
                       FUSION_SWARMBOARD_COMMAND=shutil.which("swarmboard"))
            goal = "Review 'quoted text' and $(touch injected)"
            result = subprocess.run([*LAUNCH, "teamwork", "--run-id", "trial", goal],
                                    cwd=cwd, env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 7, result.stderr)
            flag, prompt = json.loads((cwd / "argv.json").read_text())
            self.assertEqual(flag, "--prompt-interactive")
            self.assertTrue(prompt.startswith(f"/teamwork {goal}"))
            self.assertFalse((cwd / "injected").exists())
            # Reusing a run must preserve existing channels and their contents.
            subprocess.run(["swarmboard", "post", "swarms/trial/general", "Prior handoff",
                            "--as", "agy-trial-1"], cwd=cwd, env=env, capture_output=True, check=True)
            retry = subprocess.run([*LAUNCH, "teamwork", "--run-id", "trial", goal],
                                   cwd=cwd, env=env, capture_output=True, text=True)
            self.assertEqual(retry.returncode, 7)
            self.assertNotIn("Could not prepare", retry.stderr)
            channels = subprocess.check_output(
                ["swarmboard", "channels", "swarms/trial", "--as", "agy-trial-lead", "--json"],
                cwd=cwd, env=env, text=True)
            rows = json.loads(channels)["channels"]
            self.assertEqual({r["path"]: r["kind"] for r in rows},
                             {"swarms/trial/general": "chat", "swarms/trial/work": "tasks"})
            self.assertEqual({r["path"]: r["messages"] for r in rows},
                             {"swarms/trial/general": 1, "swarms/trial/work": 0})
