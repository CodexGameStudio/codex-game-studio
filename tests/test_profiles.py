"""Exercise portable profiles on temporary, isolated projects, without engine licenses."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio import profiles, runner


class ProfileTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="studio profile ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def put(self, name, text=""):
        path = self.root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(text, encoding="utf8")
        return path

    def test_detection_prioritizes_real_projects_and_avoids_ambiguous_choices(self):
        self.assertEqual(profiles.detect(self.root), "custom")
        self.put("package.json", '{"scripts":{"test":"node test.mjs"}}')
        self.assertEqual(profiles.detect(self.root), "custom")
        self.put("art.blend")
        self.assertEqual(profiles.detect(self.root), "blender")
        self.put("index.html")
        self.assertEqual(profiles.detect(self.root), "web")
        self.put("project.godot")
        self.assertEqual(profiles.detect(self.root), "godot")
        self.put("conflict.uproject")
        self.assertEqual(profiles.detect(self.root), "custom")
        with self.assertRaises(ValueError):
            profiles.make_profile("unsupported", self.root)

    def test_portable_profiles(self):
        for name in profiles.ENGINES:
            with self.subTest(engine=name):
                config = runner.validate(profiles.make_profile(name, self.root))
                self.assertEqual(config["engine"], name)
                self.assertIn("check", config["commands"])
                self.assertNotIn(str(self.root), str(config))
                self.assertNotIn(str(Path.home()), str(config))

    def test_multiple_entries_and_untrusted_descriptor_tokens(self):
        self.put("One.uproject")
        other = self.put("Two.uproject")
        with self.assertRaises(ValueError):
            profiles.make_profile("unreal", self.root)
        other.rename(self.root / (self.root.name + ".uproject"))
        commands = profiles.make_profile("auto", self.root)["commands"]
        self.assertIn(self.root.name + ".uproject", commands["check"]["requires"])
        self.put("source{root}.blend")
        with self.assertRaises(ValueError):
            profiles.make_profile("blender", self.root)

    def test_unity_uses_project_version_instead_of_latest(self):
        self.put("ProjectSettings/ProjectVersion.txt", "m_EditorVersion: 2022.3.22f1\n")
        (self.root / "Assets").mkdir()
        old = self.put("Unity/Hub/Editor/2022.3.22f1/Editor/Unity.exe")
        newest = self.put("Unity/Hub/Editor/6000.6.0f1/Editor/Unity.exe")
        self.assertEqual(profiles.detect(self.root), "unity")
        with (
            patch.object(profiles.sys, "platform", "win32"),
            patch.object(profiles.os, "environ", {**profiles.os.environ, "ProgramFiles": str(self.root)}),
        ):
            self.assertEqual(profiles._unity_editor(self.root), old)
            self.assertEqual(profiles._unity_editor(None), newest)
            old.unlink()
            self.assertIsNone(profiles._unity_editor(self.root))

    def test_unreal_respects_association(self):
        self.put("Sample.uproject", '{"EngineAssociation":"5.9"}')
        intended = self.put("Epic Games/UE_5.9/Engine/Binaries/Win64/UnrealEditor-Cmd.exe")
        self.put("Epic Games/UE_5.10/Engine/Binaries/Win64/UnrealEditor-Cmd.exe")
        with (
            patch.object(profiles.sys, "platform", "win32"),
            patch.object(profiles, "_windows_build", return_value=None),
            patch.object(profiles.os, "environ", {**profiles.os.environ, "ProgramFiles": str(self.root)}),
        ):
            self.assertEqual(profiles._unreal_editor(self.root), intended)

    def test_web_only_wires_existing_scripts_and_never_installs(self):
        self.put(
            "package.json",
            json.dumps(
                {
                    "dependencies": {"three": "0.1.0"},
                    "scripts": {
                        "build": "some-build",
                        "test:e2e": "some-test",
                        "test:unit": "some-unit",
                    },
                }
            ),
        )
        config = profiles.make_profile("auto", self.root)
        self.assertEqual(config["engine"], "web")
        self.assertEqual(
            {k: v["argv"] for k, v in config["commands"].items()},
            {
                "check": ["npm", "run", "test:unit"],
                "playtest": ["npm", "run", "test:e2e"],
                "build": ["npm", "run", "build"],
            },
        )
        self.put("package.json", '{"scripts":null}')
        commands = profiles.make_profile("web", self.root)["commands"]
        self.assertEqual(list(commands), ["check"])
        with self.assertRaises(runner.ConfigError):
            runner.resolve(commands["check"], self.root, self.root, {})

    def test_custom_runs_real_project_test_and_propagates_failure(self):
        self.put("tests/check.py", "print('checked')\n")
        self.put("tests/playtest.py", "raise SystemExit(7)\n")
        commands = profiles.make_profile("auto", self.root)["commands"]
        self.assertEqual(
            runner.run_step(self.root, self.root, "check", commands["check"], {})["status"], "passed"
        )
        self.assertEqual(
            runner.run_step(self.root, self.root, "playtest", commands["playtest"], {})["status"],
            "failed",
        )

    def test_engine_reports_match_the_runner_contract(self):
        self.put("ProjectSettings/ProjectVersion.txt")
        self.put("Sample.uproject")
        for engine, tool in (("unity", "STUDIO_UNITY_EDITOR"), ("unreal", "STUDIO_UNREAL_EDITOR")):
            spec = profiles.make_profile(engine, self.root)["commands"]["playtest"]
            for passes in (True, False):
                with self.subTest(engine=engine, passes=passes):

                    def invoke(argv, root, out, log, timeout, engine=engine, passes=passes):
                        if engine == "unity":
                            target = Path(argv[argv.index("-testResults") + 1])
                            target.write_text(
                                f'<test-run result="Passed" passed="{int(passes)}" failed="0"/>'
                            )
                        else:
                            target = Path(
                                next(
                                    a.split("=", 1)[1]
                                    for a in argv
                                    if a.startswith("-ReportExportPath=")
                                )
                            )
                            target.mkdir()
                            (target / "index.json").write_text(
                                json.dumps({"failed": 0, "succeeded": int(passes)})
                            )
                        return 0

                    with patch.object(runner, "invoke", side_effect=invoke):
                        result = runner.run_step(
                            self.root, self.root, f"{engine}-{passes}", spec, {tool: sys.executable}
                        )
                    self.assertEqual(result["status"], "passed" if passes else "failed")

    def test_import_and_validation_reject_error_text_despite_zero_exit(self):
        self.put("project.godot")
        self.put("Sample.uproject")
        for engine, tool in (("unreal", "STUDIO_UNREAL_EDITOR"), ("godot", "STUDIO_GODOT")):
            command = profiles.make_profile(engine, self.root)["commands"]["check"]

            def invoke(argv, root, out, log, timeout):
                log.write_text("SCRIPT ERROR: Can't load resource", encoding="utf8")
                return 0

            with patch.object(runner, "invoke", side_effect=invoke):
                result = runner.run_step(self.root, self.root, engine, command, {tool: sys.executable})
            self.assertEqual(result["status"], "failed")

    def test_godot_requires_both_test_script_and_result(self):
        self.put("project.godot")
        command = profiles.make_profile("auto", self.root)["commands"]["playtest"]
        with patch.object(runner, "invoke", return_value=0) as launch:
            result = runner.run_step(
                self.root, self.root, "missing", command, {"STUDIO_GODOT": sys.executable}
            )
            self.assertEqual(result["status"], "blocked")
            launch.assert_not_called()
            self.put("tests/playtest.gd")
            result = runner.run_step(
                self.root, self.root, "no-result", command, {"STUDIO_GODOT": sys.executable}
            )
            self.assertEqual(result["status"], "failed")

    def test_portable_godot_prefers_console_and_honors_explicit_override(self):
        self.put("project.godot")
        base = ".studio/tools/godot/Godot_v4.8-stable_win64"
        gui = self.put(base + ".exe")
        console = self.put(base + "_console.exe")
        with (
            patch.object(profiles.sys, "platform", "win32"),
            patch.object(profiles.shutil, "which", return_value=None),
        ):
            tools = profiles.discover_tools(self.root)
            self.assertEqual(Path(tools["STUDIO_GODOT"]), console)
            console.unlink()
            tools = profiles.discover_tools(self.root)
            self.assertEqual(Path(tools["STUDIO_GODOT"]), gui)
            spec = profiles.make_profile("auto", self.root)["commands"]["check"]
            with patch.object(profiles.os, "environ", {**profiles.os.environ, "STUDIO_GODOT": sys.executable}):
                args = runner.resolve(spec, self.root, self.root, tools)
                self.assertEqual(Path(args[0]), Path(sys.executable))


if __name__ == "__main__":
    unittest.main()
