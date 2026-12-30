"""Check the offline updater against isolated project fixtures."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import update


class UpdateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.plan = self.root / "docs/Plan.md"
        self.config = self.root / "studio.json"
        self.config.write_text(json.dumps({"workspace": "project", "phase": "review"}))
        self.files = list(update.RELEASES)
        self.before = b"Earlier version\r\n"
        for rel in self.files:
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(self.before)
        self.plan.write_text("Keep my answers")
        versions = {rel: dict(data, fixture=update.digest(self.before))
                    for rel, data in update.RELEASES.items()}
        self.enterContext(patch.object(update, "RELEASES", versions))

    def test_preview_apply_and_repeat(self):
        update.update(self.root)
        self.assertFalse((self.root / ".studio").exists())
        update.update(self.root, True)
        update.update(self.root, True)
        backup, = (self.root / ".studio/backups").iterdir()
        for rel in self.files:
            self.assertEqual((backup / rel).read_bytes(), self.before)
            self.assertEqual((self.root / rel).read_bytes(), (update.ROOT / rel).read_bytes())
        self.assertEqual(self.plan.read_text(), "Keep my answers")
        self.assertEqual(json.loads(self.config.read_text())["phase"], "review")

    def test_custom_file_blocks_all_writes(self):
        (self.root / self.files[-1]).write_text("Local edit")
        with self.assertRaisesRegex(ValueError, "Custom"):
            update.update(self.root, True)
        self.assertEqual((self.root / self.files[0]).read_bytes(), self.before)
        self.assertFalse((self.root / ".studio").exists())

    def test_restore_on_second_write_failure(self):
        original = update.replace

        def fail_once(path, data):
            if path == self.root / self.files[1]:
                raise OSError("Simulated write failure")
            original(path, data)

        with patch.object(update, "replace", fail_once), self.assertRaises(OSError):
            update.update(self.root, True)
        for rel in self.files:
            self.assertEqual((self.root / rel).read_bytes(), self.before)

    def test_reject_template(self):
        self.config.write_text('{"workspace":"template"}')
        with self.assertRaisesRegex(ValueError, "initialized"):
            update.update(self.root, True)
