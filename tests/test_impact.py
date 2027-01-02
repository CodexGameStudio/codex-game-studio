"""Exercise impact against real staged and unstaged Git changes."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from studio import impact


class ImpactTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Studio test")
        self.git("config", "user.email", "studio@example.test")
        self.write("studio.json", {
            "name": "Fixture",
            "engine": "web",
            "commands": {
                "core": {"argv": [sys.executable, "-c", "print('core check')"]},
                "route": {"argv": [sys.executable, "-c", "print('route check')"]},
                "extra": {"argv": [sys.executable, "-c", "print('extra check')"]},
            },
            "pipelines": {"verify": ["core", "route", "extra"]},
        })
        self.write("workflow/systems.json", {
            "systems": {
                "gameplay": {"paths": ["src"], "checks": ["core"]},
                "presentation": {"paths": ["ui"], "checks": ["core", "route"]},
                "saves": {"paths": ["saves"], "checks": ["extra"]},
            },
            "relationships": [
                {"source": "gameplay", "target": "presentation", "reason": "Feedback event"},
                {"source": "presentation", "target": "gameplay", "reason": "Player input"},
            ],
        })
        self.write(".gitignore", ".studio/\n")
        self.write("src/main.txt", "before")
        self.write("src/remove.txt", "delete")
        self.write("src/rename.txt", "unchanged")
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def write(self, relative, value):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")

    def test_git_layers_and_cyclic_cascade(self):
        self.git("mv", "src/rename.txt", "src/renamed.txt")
        self.git("commit", "-qm", "rename")
        self.write("src/main.txt", "staged")
        self.git("add", "src/main.txt")
        self.write("src/main.txt", "working")
        (self.root / "src/remove.txt").unlink()
        self.write("src/new unicode \u2603.txt", "new")
        result = impact.analyze(self.root, "HEAD~1")
        self.assertEqual(result["direct"], ["gameplay"])
        self.assertEqual(result["affected"], ["gameplay", "presentation"])
        self.assertEqual(result["checks"], ["core", "route"])
        self.assertEqual(result["mode"], "targeted")
        rows = result["changes"]
        self.assertIn({"layer": "committed", "status": "R100", "path": "src/renamed.txt",
                       "previous": "src/rename.txt"}, rows)
        self.assertIn({"layer": "staged", "status": "M", "path": "src/main.txt"}, rows)
        self.assertIn({"layer": "unstaged", "status": "M", "path": "src/main.txt"}, rows)
        self.assertIn({"layer": "unstaged", "status": "D", "path": "src/remove.txt"}, rows)
        self.assertIn({"layer": "untracked", "status": "?", "path": "src/new unicode \u2603.txt"}, rows)

    def test_unmapped_and_global_changes_broaden(self):
        self.write("unknown.asset", "new")
        self.write("package-lock.json", "{}")
        result = impact.analyze(self.root, "HEAD")
        self.assertEqual(result["mode"], "broad")
        self.assertEqual(result["affected"], ["gameplay", "presentation", "saves"])
        self.assertEqual(result["checks"], ["core", "route", "extra"])
        self.assertEqual(result["globalChanges"], ["package-lock.json"])
        self.assertEqual(result["unmapped"], ["package-lock.json", "unknown.asset"])

    def test_nx_provider_relationship_orientation(self):
        fixture = {
            "nodes": {"gameplay": {"data": {"root": "src"}}, "saves": {"data": {"root": "saves"}}},
            "dependencies": {"saves": [{"source": "saves", "target": "gameplay", "type": "static"}]},
        }
        self.write("src/main.txt", "changed")
        with patch("studio.impact.nx_graph", return_value=(fixture, "")):
            result = impact.analyze(self.root, "HEAD")
        self.assertEqual(result["affected"], ["gameplay", "presentation", "saves"])
        self.assertEqual(result["checks"], ["core", "route", "extra"])

    def test_validation_records_real_results_and_input_fingerprint(self):
        self.write("src/new.txt", "one")
        before = impact.fingerprint(self.root, "HEAD")
        checked = impact.validate(self.root, "HEAD")
        self.assertTrue(checked["passed"])
        self.assertEqual(checked["fingerprint"], before)
        self.assertEqual([row["status"] for row in checked["validation"]], ["fresh", "fresh"])
        self.assertTrue((self.root / checked["validation"][0]["report"]).is_file())
        self.write("src/new.txt", "two")
        self.assertNotEqual(before, impact.fingerprint(self.root, "HEAD"))


if __name__ == "__main__":
    unittest.main()
