import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import tomllib
import unittest
from unittest.mock import patch

from studio.director import hook_context, require_director, set_director


FIRST = "director-session-0001"
SECOND = "director-session-0002"
TEMPLATE = Path(__file__).resolve().parents[1]


class DirectorTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "game"
        self.root.mkdir()
        self.git(self.root, "init", "-q")
        self.git(
            self.root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "commit", "--allow-empty", "-qm", "fixture",
        )

    @staticmethod
    def git(root, *args):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)

    def test_same_chat_resumes_in_worktree_then_hands_over(self):
        worker = self.root.parent / "worker"
        self.git(self.root, "worktree", "add", "--detach", str(worker), "HEAD")

        with patch("studio.director.current_thread", return_value=FIRST):
            set_director(self.root)
            set_director(self.root)
            require_director(worker)
        with patch("studio.director.current_thread", return_value=SECOND):
            with self.assertRaisesRegex(ValueError, "Another Codex thread"):
                set_director(worker)
            with self.assertRaisesRegex(ValueError, "outside"):
                require_director(worker)
        with patch("studio.director.current_thread", return_value=FIRST):
            set_director(self.root, SECOND)
            with self.assertRaisesRegex(ValueError, "outside"):
                require_director(self.root)
        with patch("studio.director.current_thread", return_value=SECOND):
            require_director(worker)
            other_game = self.root.parent / "other"
            other_game.mkdir()
            self.git(other_game, "init", "-q")
            with self.assertRaisesRegex(ValueError, "register"):
                require_director(other_game)

    def test_missing_host_identity_cannot_register(self):
        with patch("studio.director.current_thread", return_value=None):
            with self.assertRaisesRegex(ValueError, "No usable Codex thread"):
                set_director(self.root)

    def test_hooks_advertise_role_without_registering_the_chat(self):
        (self.root / "studio.json").write_text(
            json.dumps({"workspace": "project", "phase": "questionnaire"}), encoding="utf-8"
        )
        event = {"hook_event_name": "SessionStart"}
        with patch("studio.director.current_thread", return_value=FIRST):
            response = hook_context(event, self.root)
            self.assertIn("unverified", response["hookSpecificOutput"]["additionalContext"])
            with self.assertRaisesRegex(ValueError, "register"):
                require_director(self.root)
            set_director(self.root)
            response = hook_context(event, self.root)
            self.assertIn("Registered Director", response["hookSpecificOutput"]["additionalContext"])
        worker = hook_context({"hook_event_name": "SubagentStart"}, self.root)
        self.assertIn("You are a worker", worker["hookSpecificOutput"]["additionalContext"])

    def test_shipped_hook_command_is_executable(self):
        hooks = json.loads((TEMPLATE / ".codex/hooks.json").read_text(encoding="utf-8"))
        config = tomllib.loads((TEMPLATE / ".codex/config.toml").read_text(encoding="utf-8"))
        self.assertTrue(config["features"]["multi_agent"])
        self.assertNotIn("agents", config)
        for event, groups in hooks["hooks"].items():
            command = groups[0]["hooks"][0]["command"]
            result = subprocess.run(
                command, shell=True, cwd=TEMPLATE,
                input=json.dumps({"hook_event_name": event}), text=True, capture_output=True,
                check=True, timeout=8,
            )
            if event == "SubagentStart":
                output = json.loads(result.stdout)
                self.assertEqual(output["hookSpecificOutput"]["hookEventName"], event)
            else:
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
