"""Tests use disposable projects and never open a real Codex chat."""

import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import launcher
from studio import desk
from studio.runner import ConfigError, load, write_json


class LauncherTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.parent = Path(tmp.name).resolve()
        self.choices = {**desk.DEFAULTS, "Engine": "Unity", "Interview": "Quick"}
        self.root = launcher.create(self.parent, "Game & friends", self.choices)

    def cli(self, *args, expect=0):
        r = subprocess.run(
            [sys.executable, "-B", "studio.py", *args],
            cwd=self.root,
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(r.returncode, expect, r.stderr)
        return r.stdout + r.stderr

    def production(self):
        self.cfg = load(self.root)
        self.cfg.update(phase="production", engine="web")
        write_json(self.root / "studio.json", self.cfg)

    def test_no_model_pins_in_new_project_and_warn_on_old_defaults(self):
        self.assertEqual(desk.project_overrides(self.root), [])
        path = self.root / ".codex/config.toml"
        path.write_text(
            'model="custom"\n[agents]\ndefault_subagent_reasoning_effort="medium"\n'
        )
        self.assertIn("model=custom, agent effort=medium", desk.brief(self.root))

    def test_first_chat(self):
        desk.save_preferences(self.root, self.choices)
        self.assertEqual(desk.preferences(self.root), self.choices)
        self.assertEqual(load(self.root)["candidate"], "unity")
        msg = desk.prompt(
            self.choices, "a + b & 日本語 #1 ?path=/wrong", "questionnaire"
        )
        uri = launcher.chat_link(self.root, msg)
        self.assertEqual(
            parse_qs(urlsplit(uri).query), {"path": [str(self.root)], "prompt": [msg]}
        )
        self.assertIn("at most three", msg)
        self.assertIn("approval", msg)
        self.assertIn("Paused", self.cli("brief"))
        self.assertIn("paused", self.cli("claim", "map", "design", expect=2))
        self.assertFalse((self.root / ".studio/tasks.sqlite").exists())

    def test_design_handoff_and_resume(self):
        self.choices["Interview"] = "Let AI cook"
        self.assertIn("delegate", desk.prompt(self.choices, "game", "questionnaire"))
        self.assertIn("pending review", desk.prompt(self.choices, "", "review"))
        self.assertNotIn("$new-game", desk.prompt(self.choices, "", "production"))

    def test_long_idea_kept(self):
        msg = "$new-game " + "水" * 2000
        link = launcher.chat_link(self.root, msg)
        self.assertLess(len(link), 1900)
        (draft,) = (self.root / ".studio").glob("idea-*.txt")
        self.assertEqual(draft.read_text(encoding="utf8"), msg)
        self.assertIn(draft.name, link)

    def test_preserve_existing(self):
        for name in ("Game & friends", "..", "a/b", "x\\y", ""):
            with self.assertRaises(ConfigError):
                launcher.create(self.parent, name, self.choices)
        path = self.root / "docs/Plan.md"
        path.write_text("keep")
        cfg = load(self.root)
        desk.save_preferences(self.root, desk.DEFAULTS)
        self.assertEqual(path.read_text(), "keep")
        self.assertEqual(load(self.root), cfg)

    def test_concurrent_ownership(self):
        self.production()

        def claim(owner):
            try:
                desk.task(self.root, "claim", "combat", owner)
                return owner
            except ConfigError:
                return None

        with ThreadPoolExecutor(2) as pool:
            winners = list(filter(None, pool.map(claim, ["design", "gameplay"])))
        self.assertEqual(len(winners), 1)
        self.assertIn("combat -> " + winners[0], self.cli("brief"))
        self.cli("release", "combat", "wrong", expect=2)
        self.cli("release", "combat", winners[0])
        self.assertEqual(self.cli("tasks"), "")

    def test_strict_verify_and_failure_summary(self):
        self.production()
        self.cfg.update(
            commands={"check": {"argv": ["{python}", "-c", "pass"]}},
            pipelines={"verify": ["check"]},
        )
        write_json(self.root / "studio.json", self.cfg)
        self.assertIn("playtest", self.cli("verify", "--require-playtest", expect=2))
        self.cli("verify")
        self.assertIn("No passing playtest", self.cli("latest", "--short"))
        self.cfg["commands"]["playtest"] = {
            "argv": ["{python}", "-c", "pass"],
            "evidence": ["missing.png"],
        }
        self.cfg["pipelines"]["verify"].append("playtest")
        write_json(self.root / "studio.json", self.cfg)
        self.cli("verify", "--require-playtest", expect=1)
        summary = self.cli("latest", "--short")
        self.assertIn("missing.png", summary)
        self.assertIn("playtest failed", summary)
        self.assertLess(len(summary), len(self.cli("latest")))
