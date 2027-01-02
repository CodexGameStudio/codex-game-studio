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

    def test_delegation_enabled_for_all_team_preferences(self):
        import tomllib

        for team in desk.OPTIONS["Team"]:
            choices = {**desk.DEFAULTS, "Team": team}
            root = launcher.create(self.parent, team, choices)
            path = root / ".codex/config.toml"
            config = tomllib.loads(path.read_text())
            self.assertTrue(config["features"]["multi_agent"])
            self.assertNotIn("agents", config)
            self.assertTrue(config["mcp_servers"]["game_studio"]["enabled"])
            original = path.read_bytes()
            desk.save_preferences(root, desk.DEFAULTS)
            self.assertEqual(path.read_bytes(), original)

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
        self.assertIn("next design question", msg)
        self.assertIn("Finish engine-independent setup", msg)
        self.assertIn("approval", msg)
        self.assertIn("Paused", self.cli("brief"))
        self.assertIn("paused", self.cli("claim", "map", "design", expect=2))
        self.assertFalse((self.root / ".studio/tasks.sqlite").exists())

    def test_design_handoff_and_resume(self):
        self.choices["Interview"] = "Draft for me"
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
        with self.assertRaises(ConfigError):
            desk.task(self.root, "release", "combat", "wrong")
        desk.task(self.root, "release", "combat", winners[0])
        self.assertEqual(desk.claims(self.root), [])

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

    def test_production_defaults_and_settings_integrity(self):
        self.assertEqual(desk.DEFAULTS["Team"], "Studio chats")
        self.assertEqual(desk.DEFAULTS["First goal"], "Director recommends")
        self.assertEqual(desk.DEFAULTS["Reasoning"], "Match the task")
        self.assertEqual(desk.DEFAULTS["Fast mode advice"], "No suggestions")
        self.assertEqual(desk.DEFAULTS["Playtest evidence"], "Playable milestones")
        config = self.root / ".codex/config.toml"
        before = config.read_bytes()
        for name, opts in desk.OPTIONS.items():
            for choice, meaning in opts.items():
                config_choices = {**desk.DEFAULTS, name: choice}
                desk.save_preferences(self.root, config_choices)
                self.assertEqual(desk.preferences(self.root), config_choices)
                self.assertIn(
                    meaning, desk.prompt(config_choices, "idea", "questionnaire")
                )
                if name in desk.EDITABLE:
                    for phase in ["review", "production"]:
                        self.assertIn(meaning, desk.prompt(config_choices, "", phase))
        self.assertEqual(before, config.read_bytes())
        self.assertEqual(desk.project_overrides(self.root), [])

    def test_legacy_choices_and_strict_mode(self):
        import json

        self.production()
        path = self.root / ".studio/preferences.json"
        path.parent.mkdir(exist_ok=True)
        old = {k: self.choices[k] for k in desk.BASE_KEYS}
        old["Team"] = "One chat"
        write_json(path, old)
        saved = desk.preferences(self.root)
        self.assertEqual(saved["Team"], "One chat")
        self.assertEqual(saved["Reasoning"], "Match the task")
        saved["Playtest evidence"] = "Every verification"
        desk.save_preferences(self.root, saved)
        self.assertEqual(json.loads(path.read_text()), old)
        self.cfg.update(
            commands={"check": {"argv": ["{python}", "-c", "pass"]}},
            pipelines={"verify": ["check"]},
        )
        write_json(self.root / "studio.json", self.cfg)
        for args in [("verify",), ("run", "verify")]:
            self.assertIn("playtest", self.cli(*args, expect=2))
        self.cli("run", "check")
        self.cfg["commands"]["playtest"] = {"evidence": ["proof.txt"]}
        self.cfg["commands"]["playtest"]["argv"] = [
            "{python}",
            "-c",
            "from pathlib import Path;import sys;Path(sys.argv[1],'proof.txt').write_text('ok')",
            "{out}",
        ]
        self.cfg["pipelines"]["verify"].append("playtest")
        write_json(self.root / "studio.json", self.cfg)
        self.cli("verify")
        self.assertIn("playtest passed", self.cli("latest", "--short"))

    def test_short_summary_keeps_late_failure(self):
        report = {
            "target": "verify",
            "status": "failed",
            "steps": [{"name": str(i), "status": "passed"} for i in range(7)]
            + [
                {"name": "playtest", "status": "failed", "reason": "Missing screenshot"}
            ],
        }
        path = self.root / ".studio/latest.json"
        path.parent.mkdir(exist_ok=True)
        write_json(path, report)
        self.assertIn("Missing screenshot", self.cli("latest", "--short"))

    def test_site_choice_parity(self):
        import json

        src = (launcher.ROOT / "site/options.js").read_text(encoding="utf8")
        schema = json.loads(src.split("const studio = ")[1].strip().removesuffix(";"))
        self.assertEqual(schema["options"], desk.OPTIONS)
        self.assertEqual(schema["bible"], desk.BIBLE)
        self.assertEqual(schema["guard"], desk.GUARD)
        self.assertEqual(schema["approval"], desk.APPROVAL)
        self.assertEqual(schema["editable"], list(desk.EDITABLE))

    def test_old_draft_preference_works_in_both_versions(self):
        old = {k: self.choices[k] for k in desk.BASE_KEYS}
        old["Interview"] = desk.LEGACY_DRAFT
        path = self.root / ".studio/preferences.json"
        path.parent.mkdir(exist_ok=True)
        write_json(path, old)
        choices = desk.preferences(self.root)
        self.assertEqual(choices["Interview"], "Draft for me")
        (self.root / "studio/desk.py").write_text("old version")
        desk.save_preferences(self.root, choices)
        self.assertIn(desk.LEGACY_DRAFT, path.read_text())
        self.assertEqual(desk.preferences(self.root), choices)

    def test_bible_and_release_target(self):
        choices = {**desk.DEFAULTS, "Destination": "Website"}
        draft = desk.prompt(choices, "game", "questionnaire")
        for word in (
            "M0",
            "M100",
            "game bible",
            "delegates executable work",
            "web link",
            "approval",
        ):
            self.assertIn(word, draft)
        choices["Engine"] = "Unity"
        fixed = desk.prompt(choices, "game", "questionnaire")
        self.assertNotIn("web link", fixed)
        self.assertIn("Unity", fixed)
        self.assertNotIn("M100", desk.prompt(choices, "", "production"))
