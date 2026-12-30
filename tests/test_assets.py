import json
import os
import runpy
import shutil
import subprocess
import sys
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from studio import asset_mcp as assets


class StudioAssetsTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name).resolve()
        self.enterContext(patch.object(assets.mcp, "ROOT", self.project))
        self.art = self.project / "Source Art"
        self.art.mkdir()

    def test_godot_scene(self):
        path = self.art / "level.tscn"
        path.write_text(
            '[gd_scene format=3]\n[ext_resource type="PackedScene" id="p"]\n'
            '[node name="Level" type="Node2D"]\n[node name="Player" parent="." instance=ExtResource("p")]\n'
            '[node name="Sky" type="Sprite2D" parent="."]\ntext = "arbitrary content"\n'
            '[connection signal="ready" from="." to="." method="start"]\n',
            encoding="utf-8",
        )
        reply = assets.handle("godot_scene", {"path": "Source Art/level.tscn"})
        self.assertFalse(reply["isError"])
        text = reply["content"][0]["text"]
        summary = json.loads(text)
        self.assertNotIn("arbitrary content", text)
        self.assertEqual(summary["header_counts"], {"node": 3, "ext_resource": 1, "connection": 1})
        self.assertEqual(summary["sample"][0]["name"], "Level")
        self.assertEqual(summary["node_types"]["instance"], 1)

    def test_invalid_input(self):
        (self.art / "fake.tscn").write_text("not a Godot scene")
        for name, path in [
            ("godot_scene", "../other.tscn"),
            ("godot_scene", "Source Art/fake.tscn"),
            ("blender_scene", "c:/missing.blend"),
            ("blender_scene", "file.py"),
        ]:
            with self.subTest(name=name, path=path):
                self.assertTrue(assets.handle(name, {"path": path})["isError"])
        self.assertTrue(
            assets.handle("blender_scene", {"path": "file.blend", "script": "x"})["isError"]
        )

    def test_live_scene_scope_and_freshness(self):
        self.assertTrue(assets.handle("live_scene", {})["isError"])
        (self.art / "robot.blend").touch()
        folder = self.project / ".studio" / "blender"
        folder.mkdir(parents=True)
        record = {
            "root": str(self.project),
            "file": "Source Art/robot.blend",
            "scene": "Bay",
            "updated": time.time(),
        }
        for override in [
            {"updated": time.time() - 9},
            {"updated": time.time() + 60},
            {"root": "elsewhere"},
            {"file": "../robot.blend"},
            {"paused": True},
        ]:
            with self.subTest(override=override):
                (folder / "live.json").write_text(json.dumps({**record, **override}))
                self.assertTrue(assets.handle("live_scene", {})["isError"])
        (folder / "live.json").write_text(json.dumps(record))
        self.assertIn("Bay", assets.handle("live_scene", {})["content"][0]["text"])

    def test_publisher_toggle_and_unsaved_guard(self):
        # Model the GUI timer contract in a temporary project without opening a window.
        callbacks = []
        timers = SimpleNamespace(
            register=lambda fn, **kw: callbacks.append(fn),
            is_registered=callbacks.__contains__,
            unregister=callbacks.remove,
        )
        scene = self.art / "test.blend"
        scene.touch()
        scripts = self.project / "studio"
        scripts.mkdir()
        script = scripts / "blender_live.py"
        shutil.copyfile(Path(assets.__file__).with_name(script.name), script)
        bpy = SimpleNamespace(
            app=SimpleNamespace(timers=timers, driver_namespace={}, background=False),
            data=SimpleNamespace(is_saved=True, is_dirty=True, filepath=str(scene)),
        )
        with patch.dict(sys.modules, {"bpy": bpy}), patch("builtins.print"):
            runpy.run_path(str(script))
            self.assertEqual(len(callbacks), 1)
            self.assertEqual(callbacks[0](), 2.0)
            payload = json.loads((self.project / ".studio/blender/live.json").read_text())
            self.assertTrue(payload["paused"])
            self.assertNotIn("scene", payload)
            runpy.run_path(str(script))
            self.assertFalse(callbacks)

    @unittest.skipUnless(
        os.environ.get("STUDIO_TEST_BLENDER") == "1", "Set STUDIO_TEST_BLENDER=1 for Blender"
    )
    def test_blender_stdio(self):
        blender = (
            os.environ.get("STUDIO_BLENDER")
            or assets.sibling("profiles").discover_tools()["STUDIO_BLENDER"]
        )
        target = self.art / "robot.blend"
        script = (
            'import bpy,sys; bpy.context.active_object.name="Test Robot"; '
            "bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])"
        )
        subprocess.run(
            [
                blender,
                "--background",
                "--factory-startup",
                "--offline-mode",
                "--disable-autoexec",
                "--python-exit-code",
                "2",
                "--python-expr",
                script,
                "--",
                str(target),
            ],
            capture_output=True,
            timeout=60,
            check=True,
        )
        timestamp = target.stat().st_mtime_ns
        scripts = self.project / "studio"
        scripts.mkdir()
        for file in ("mcp_server.py", "asset_mcp.py", "profiles.py", "blender_live.py"):
            shutil.copyfile(Path(assets.__file__).with_name(file), scripts / file)
        meta = {
            assets.mcp.PREFIX + "protocolVersion": assets.mcp.MODERN,
            assets.mcp.PREFIX + "clientCapabilities": {},
        }
        call = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "blender_scene",
                "_meta": meta,
                "arguments": {"path": "Source Art/robot.blend"},
            },
        }
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(scripts / "asset_mcp.py")],
            input=json.dumps(call) + "\n",
            text=True,
            capture_output=True,
            timeout=65,
            check=True,
        )
        result = json.loads(proc.stdout)["result"]
        self.assertFalse(result["isError"], result)
        summary = json.loads(result["content"][0]["text"])
        self.assertIn("Test Robot", summary["objects"]["sample"])
        self.assertEqual(summary["scenes"]["count"], 1)
        subprocess.run(
            [
                blender,
                "--background",
                "--factory-startup",
                "--offline-mode",
                "--disable-autoexec",
                str(target),
                "--python-exit-code",
                "2",
                "--python",
                str(scripts / "blender_live.py"),
            ],
            capture_output=True,
            timeout=60,
            check=True,
        )
        snapshot = assets.live_scene()
        self.assertEqual(snapshot["active_object"], "Test Robot")
        self.assertEqual(snapshot["file"], "Source Art/robot.blend")
        self.assertEqual(snapshot["object_count"], 3)
        self.assertEqual(target.stat().st_mtime_ns, timestamp)


if __name__ == "__main__":
    unittest.main()
