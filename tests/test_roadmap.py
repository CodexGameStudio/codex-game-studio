"""Check that review and approval use the same validated plan."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from studio import roadmap, setup
from studio.runner import ConfigError, load, write_json

ROOT = Path(__file__).resolve().parents[1]

PLAN = """# Beacon Bay

## Game bible

The player pilots a rescue boat.

- F001 | Helm | Move the rescue boat | Turn right and confirm the crossing changes
- F002 | Rescue | Bring one sailor back | Pick up a sailor and return to the pier
- F003 | Deliverable | Launch from the packaged build | Confirm a fresh install opens the menu

### Art direction

Keep the first route easy to read.

## Milestones

- M0 | Boat handling | F001 | Navigate the practice channel
- M25 | Rescue loop | F002 | Win or restart after drifting off course
- M100 | Release | F003 | Pass the packaging smoke test
"""


class CoverageTests(unittest.TestCase):
    def test_compact_and_single_milestone(self):
        value = roadmap.parse(PLAN)
        summary = value.view()
        self.assertIn("3 features covered across 3 milestones", summary)
        self.assertNotIn("Bring one sailor back", summary)
        focus = value.view("M25")
        self.assertIn("Bring one sailor back", focus)
        self.assertIn("Pick up a sailor and return to the pier", focus)
        self.assertIn("Win or restart after drifting off course", focus)
        self.assertNotIn("Helm", focus)
        with self.assertRaisesRegex(ConfigError, "Unknown milestone"):
            value.view("M51")

    def test_rejects_invalid_coverage(self):
        cases = [
            (
                PLAN + "\n## Notes\n- F009 | Hidden | Late task | Missing mapping",
                "outside its section",
            ),
            (PLAN.replace("M25 |", "M101 |"), "milestone ID"),
            (PLAN.replace("M25 |", "M0 |"), "duplicate milestone M0"),
            (PLAN.replace("M25 |", "M75 |").replace("M100 |", "M50 |"), "increasing"),
            (PLAN.replace("M100 |", "M87 |"), "needs M0.+M100"),
            (PLAN.replace("M0 |", "M1 |"), "needs M0.+M100"),
            (PLAN.replace("F002 | Rescue", "F001 | Rescue"), "duplicate feature F001"),
            (PLAN.replace("| F002 | Win", "| F001 | Win"), "already belongs to M0"),
            (
                PLAN.replace("| F002 | Win", "| F002, F002 | Win"),
                "already belongs to M25",
            ),
            (PLAN.replace("| F002 | Win", "| F018 | Win"), "unknown feature F018"),
            (PLAN.replace("| F002 | Win", "| F002, | Win"), "comma-separated"),
            (PLAN.replace("F002 | Rescue |", "F002 | |"), "use '- ID"),
            (PLAN.replace("F001 | Helm", "X001 | Helm"), "feature ID"),
            (PLAN.replace("F001 | Helm", "F000 | Helm"), "feature ID"),
            (PLAN.replace("- F001 |", "F001 |"), "use '- ID"),
            (PLAN.replace("- F001 | Helm |", "* F001 | Helm |"), "use '- ID"),
            (PLAN.replace("- F001 | Helm |", "- F001 Helm |"), "use '- ID"),
            (PLAN.replace("- F001 | Helm |", "- | Helm |"), "use '- ID"),
            (
                PLAN.replace("## Game bible", "## Milestones"),
                "put ## Game bible before",
            ),
            (PLAN.replace("## Milestones", "## Game bible"), "duplicate ## Game bible"),
            (PLAN.replace("## Milestones", "## Later"), "needs both"),
            (
                PLAN.replace(
                    "### Art direction",
                    "- F004 | Storm | Sail in a storm | Finish a storm rescue\n\n### Art direction",
                ),
                "Features without a milestone: F004",
            ),
        ]
        for text, message in cases:
            with (
                self.subTest(message=message),
                self.assertRaisesRegex(ConfigError, message),
            ):
                roadmap.parse(text)

    def test_narrative_subsections_and_fenced_examples(self):
        code = chr(96) * 3
        text = (
            PLAN.replace(
                "### Art direction",
                f"### Art direction\n{code}\n- F000 | Ignore\n{code}",
            ).replace(
                "## Milestones",
                "## Milestones\n\n- Verify quality before content scaling.",
            )
            + "\n## Notes\nThis prose does not add features."
        )
        self.assertIn("3 features", roadmap.parse(text).view())


class ReviewTests(unittest.TestCase):
    def setUp(self):
        parent = self.enterContext(tempfile.TemporaryDirectory())
        self.game = Path(parent).resolve() / "Beacon Bay"
        setup.init_project(ROOT, self.game, "web", with_git=False)
        self.plan = self.game / "docs/Plan.md"
        self.assertEqual(load(self.game)["roadmap_version"], 1)

    def write(self, value):
        self.plan.write_text(value, encoding="utf-8")

    def test_requires_coverage_and_revalidates_approval(self):
        self.write("Free form plan")
        with self.assertRaisesRegex(ConfigError, "needs both"):
            setup.review(self.game, "web")
        self.assertEqual(load(self.game)["phase"], "questionnaire")
        self.write(PLAN)
        revision = setup.review(self.game, "web")
        run = subprocess.run(
            [sys.executable, "-B", "studio.py", "roadmap", "M25"],
            cwd=self.game,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertIn("Bring one sailor back", run.stdout)
        self.assertNotIn("Helm", run.stdout)
        self.write(PLAN.replace("| F002 | Win", "| F018 | Win"))
        with self.assertRaisesRegex(ConfigError, "unknown feature"):
            setup.approve(self.game, revision)
        self.assertEqual(load(self.game)["phase"], "review")
        self.write(PLAN)
        self.assertEqual(setup.approve(self.game, revision)["roadmap_version"], 1)
        self.assertEqual(setup.configure(self.game, "web")["roadmap_version"], 1)

    def test_do_not_migrate_old_plan_or_config(self):
        config = load(self.game)
        del config["roadmap_version"]
        write_json(self.game / "studio.json", config)
        self.write("Existing approved prose plan")
        revision = setup.review(self.game, "web")
        self.assertNotIn("roadmap_version", setup.approve(self.game, revision))

    def test_unknown_version_fails_closed(self):
        config = load(self.game)
        config["roadmap_version"] = True
        write_json(self.game / "studio.json", config)
        self.write(PLAN)
        with self.assertRaisesRegex(ConfigError, "Unsupported roadmap version"):
            setup.review(self.game, "web")
