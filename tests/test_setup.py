"""Check real template installs without touching a game or user settings."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from studio import runner, setup

ROOT = Path(__file__).resolve().parents[1]


SCOPE = """
## Game bible
- F001 | Movement | Move along the shore | Reach the beacon with movement controls
- F002 | Delivery | Launch the installed game | Load the beach from a fresh install
## Milestones
- M0 | First route | F001 | Walk to the beacon
- M100 | Release | F002 | Start the packaged game on the target
"""


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix="game studio test ")
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name).resolve() / "Example project"
        self.dest.mkdir()

    def install(self, engine="auto", merge=False):
        return setup.init_project(ROOT, self.dest, engine, merge, False)

    def cli(self, *args, expected=0):
        out = subprocess.run(
            [sys.executable, "-B", "studio.py", *args],
            cwd=self.dest,
            capture_output=True,
            check=False,
            text=True,
            timeout=30,
        )
        self.assertEqual(out.returncode, expected, out.stdout + out.stderr)
        return out.stdout + out.stderr

    def test_blank_launcher_needs_only_destination(self):
        out = subprocess.run(
            [sys.executable, "-B", "studio.py", "new"],
            cwd=ROOT,
            check=False,
            input=f'"{self.dest}"\n',
            # Preserve empty Git configuration values after environment mocks on Windows.
            env=os.environ.copy(),
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("$new-game", out.stdout)
        cfg = runner.load(self.dest)
        self.assertEqual((cfg["workspace"], cfg["phase"]), ("project", "questionnaire"))
        self.assertEqual(cfg["engine"], "undecided")
        self.assertFalse(cfg["commands"] or cfg["pipelines"])
        self.assertFalse((self.dest / "example").exists())
        self.assertTrue((self.dest / "START HERE.md").is_file())
        self.assertEqual((self.dest / "studio/LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())
        self.assertTrue((self.dest / ".agents/skills/new-game/SKILL.md").is_file())
        self.assertNotEqual((self.dest / "AGENTS.md").read_bytes(), (ROOT / "AGENTS.md").read_bytes())
        self.assertIn("questionnaire", self.cli("doctor"))
        self.cli("mcp", "test")
        self.cli("new", expected=2)
        other = self.dest.with_name("Second game")
        self.cli("init", str(other), "--engine", "web", expected=2)
        self.assertFalse(other.exists())

    def test_concept_notes_and_empty_files_start_planning_even_with_engine_hint(self):
        (self.dest / "idea.txt").write_text("Test me")
        (self.dest / "empty.file").touch()
        (self.dest / ".git").mkdir()
        cfg = self.install("unity")
        self.assertEqual(cfg["phase"], "questionnaire")
        self.assertEqual(cfg["candidate"], "unity")
        self.assertEqual(cfg["engine"], "undecided")
        self.assertEqual((self.dest / "idea.txt").read_text(), "Test me")

    def test_planning_blocks_production_until_current_plan_is_approved(self):
        self.install()
        draft = self.dest / "docs/Plan.md"
        self.cli("review", "--engine", "custom", expected=2)
        self.cli("approve", "anything", expected=2)
        draft.write_text("   ")
        self.cli("review", "--engine", "custom", expected=2)
        draft.write_text("Mouse controls on desktop" + SCOPE)
        settings = self.dest / ".codex/config.toml"
        original = settings.read_bytes()
        for phase in ("questionnaire", "review"):
            self.assertEqual(runner.load(self.dest)["phase"], phase)
            for args in [
                ("verify",),
                ("run", "check"),
                ("configure", "--engine", "web"),
                ("worktree", "side"),
                ("mcp", "enable", "unity_editor"),
            ]:
                self.assertIn("paused", self.cli(*args, expected=2))
            self.assertFalse((self.dest / ".studio/runs").exists())
            self.assertEqual(settings.read_bytes(), original)
            self.cli("review", "--engine", "unity")
        rev = runner.load(self.dest)["revision"]
        self.cli("approve", "wrong", expected=2)
        draft.write_text("Keyboard controls on desktop" + SCOPE)
        self.cli("approve", rev, expected=2)
        self.cli("review", "--engine", "unity")
        revised = runner.load(self.dest)["revision"]
        self.assertNotEqual(revised, rev)
        self.cli("review", "--engine", "custom")
        current = runner.load(self.dest)["revision"]
        self.assertNotEqual(current, revised)
        self.cli("approve", revised, expected=2)
        self.cli("approve", current)
        cfg = runner.load(self.dest)
        self.assertEqual((cfg["engine"], cfg["phase"]), ("custom", "production"))
        self.cli("approve", current, expected=2)
        self.cli("configure", "--engine", "web", expected=2)
        tests = self.dest / "tests"
        tests.mkdir()
        for script in ("check", "playtest"):
            (tests / (script + ".py")).write_text("print('ok')")
        self.cli("configure", "--engine", "custom")
        self.assertEqual(runner.load(self.dest)["revision"], current)
        self.cli("verify")
        report = json.loads((self.dest / ".studio/latest.json").read_text())
        self.assertEqual([s["name"] for s in report["steps"]], ["check", "playtest"])

    def test_planning_config_supports_each_production_profile(self):
        for engine in setup.ENGINES:
            with self.subTest(engine=engine):
                dest = self.dest / engine
                setup.init_project(ROOT, dest, "auto", with_git=False)
                (dest / "docs/Plan.md").write_text("Test " + engine + SCOPE)
                rev = setup.review(dest, engine)
                approved = setup.approve(dest, rev)
                self.assertEqual(approved["engine"], engine)
                self.assertEqual(approved["phase"], "production")
                self.assertIn("check", approved["commands"])
                with self.assertRaises(runner.ConfigError):
                    setup.init_project(dest, dest.with_name("extra"), "auto", with_git=False)

    def test_plan_moved_to_another_project_needs_review(self):
        self.install()
        (self.dest / "docs/Plan.md").write_text("Approved location matters" + SCOPE)
        revision = setup.review(self.dest, "unity")
        moved = self.dest.rename(self.dest.with_name("Renamed"))
        with self.assertRaises(runner.ConfigError):
            setup.approve(moved, revision)
        self.assertEqual(runner.load(moved)["phase"], "review")

    def test_reference_folder_and_existing_plan_are_preserved(self):
        art = self.dest / "drawings"
        art.mkdir()
        plan = self.dest / "docs/Plan.md"
        plan.parent.mkdir()
        plan.write_text("My previous project")
        with self.assertRaises(runner.ConfigError):
            setup.init_project(ROOT, self.dest, "auto", with_git=False, new_game=True)
        self.assertEqual(plan.read_text(), "My previous project")
        self.assertFalse((self.dest / "studio.json").exists())
        plan.rename(art / "notes.md")
        config = setup.init_project(ROOT, self.dest, "auto", with_git=False, new_game=True)
        self.assertEqual(config["phase"], "questionnaire")
        self.assertEqual((art / "notes.md").read_text(), "My previous project")

    def test_reopened_review_preserves_custom_commands_and_gates_engine_change(self):
        self.install()
        plan = self.dest / "docs/Plan.md"
        plan.write_text("First milestone" + SCOPE)
        setup.approve(self.dest, setup.review(self.dest, "custom"))
        game = runner.load(self.dest)
        game["commands"]["check"]["timeout"] = 47
        runner.write_json(self.dest / "studio.json", game)
        plan.write_text("Revised direction" + SCOPE)
        revision = setup.review(self.dest, "custom")
        self.cli("verify", expected=2)
        revised = setup.approve(self.dest, revision)
        self.assertEqual(revised["commands"], game["commands"])
        plan.write_text("Approved migration proposal" + SCOPE)
        migration = setup.review(self.dest, "godot")
        with self.assertRaises(runner.ConfigError):
            setup.approve(self.dest, revision)
        self.assertEqual(setup.approve(self.dest, migration)["engine"], "godot")

    def test_custom_engine_with_real_script(self):
        checks = self.dest / "tests"
        checks.mkdir()
        (checks / "check.py").write_text("print('ok')", encoding="utf8")
        self.install()
        self.assertFalse((self.dest / "example").exists())
        self.cli("doctor")
        self.cli("verify")
        self.cli("mcp", "test")
        self.cli("mcp", "enable", "unreal_editor", "--port", "8958")
        cfg = setup.mcp_info((self.dest / ".codex/config.toml").read_text())
        self.assertTrue(cfg["unreal_editor"]["enabled"])
        self.assertEqual(cfg["unreal_editor"]["url"], "http://127.0.0.1:8958/mcp")
        self.assertFalse(cfg["unity_editor"]["enabled"])
        self.cli("mcp", "disable", "unreal_editor")
        self.cli("mcp", "enable", "unreal_editor", "--port", "65536", expected=2)

    def test_refuse_existing_settings_before_any_writes(self):
        current = self.dest / ".codex/config.toml"
        current.parent.mkdir()
        current.write_text("# user preferences\n")
        with self.assertRaises(runner.ConfigError):
            self.install()
        self.assertFalse((self.dest / "AGENTS.md").exists())
        self.assertEqual(current.read_text(), "# user preferences\n")

    def test_merge_only_when_requested(self):
        f = self.dest / "AGENTS.md"
        f.write_text("Game-specific instructions\n")
        (self.dest / "game.py").write_text("# existing game\n")
        with self.assertRaises(runner.ConfigError):
            self.install()
        self.install(merge=True)
        self.assertTrue(f.read_text(encoding="utf8").startswith("Game-specific instructions\n"))
        self.assertIn("$game-slice", f.read_text(encoding="utf8"))
        self.cli("verify", expected=2)
        old = json.loads((self.dest / "studio.json").read_text())
        self.cli("configure", "--engine", "godot")
        backup = next((self.dest / ".studio/backups").glob("*.json"))
        self.assertEqual(json.loads(backup.read_text()), old)

    def test_demo_separation_and_relocation(self):
        self.install("demo")
        self.assertTrue((self.dest / "example/index.html").exists())
        self.assertFalse((self.dest / ".studio/latest.json").exists())
        self.assertEqual(runner.load(self.dest)["pipelines"]["verify"], ["check", "playtest"])
        self.cli("run", "check")
        self.assertEqual(len(list((self.dest / ".codex/agents").glob("*.toml"))), 6)
        self.assertEqual(len(list((self.dest / ".agents/skills").glob("*/SKILL.md"))), 5)
        self.assertEqual(runner.load(self.dest)["workspace"], "project")

    def test_godot_auto_detection(self):
        (self.dest / "project.godot").write_text("config_version=5\n")
        profile = self.install()
        self.assertEqual(profile["engine"], "godot")
        settings = setup.mcp_info((self.dest / ".codex/config.toml").read_text())
        self.assertTrue(settings["studio_assets"]["enabled"])
        self.assertFalse(settings["playwright"]["enabled"])
        self.assertFalse((self.dest / "example").exists())
