"""Test the runner in disposable projects using this Python as the game process."""

import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from studio import runner


def command(source="pass", *args, **options):
    return {"argv": ["{python}", "-I", "-B", "-c", source, *args], **options}


class RunnerTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="studio runner ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.config = {"engine": "custom", "name": "Tiny game", "commands": {"check": command()}}

    def check_run(self, spec, expected, target="check"):
        self.config["commands"]["check"] = spec
        with redirect_stdout(StringIO()):
            code = runner.run(self.root, runner.validate(self.config), target, {})
        self.assertEqual(code, {"passed": 0, "failed": 1, "blocked": 2}[expected])
        report = json.loads((self.root / ".studio/latest.json").read_text(encoding="utf8"))
        folder = self.root / ".studio/runs" / report["run_id"]
        self.assertEqual(report, json.loads((folder / "report.json").read_text(encoding="utf8")))
        self.assertEqual(report["status"], expected)
        self.assertEqual(report["target"], target)
        step = report["steps"][-1]
        self.assertEqual(step["status"], expected)
        self.assertTrue((folder / step["log"]).is_file())
        if expected != "passed":
            self.assertTrue(step["reason"])
        return folder, step

    def test_bad_configuration(self):
        for spec in [
            {},
            command(extra=True),
            command(timeout=True),
            command(timeout=0),
            command(timeout=86401),
            command(verify="generic"),
            command(requires="file"),
            command(evidence=["../old.png"]),
            command(evidence=[r"run\..\old.png"]),
            command(evidence=["."]),
            command(evidence=["./"]),
            command(evidence=["bad**pattern"]),
            command(evidence=["/root/file"]),
            {"argv": "echo hi"},
            {"argv": ["x\0"]},
        ]:
            with self.subTest(spec=spec), self.assertRaises(runner.ConfigError):
                runner.validate({**self.config, "commands": {"check": spec}})
        for pipeline in [
            {"check": ["check"]},
            {"all": []},
            {"all": ["missing"]},
            {"all": ["check", "check"]},
            {"bad name": ["check"]},
        ]:
            with self.subTest(pipeline=pipeline), self.assertRaises(runner.ConfigError):
                runner.validate({**self.config, "pipelines": pipeline})
        with self.assertRaises(runner.ConfigError):
            runner.run(self.root, self.config, "unknown", {})
        self.assertFalse((self.root / ".studio").exists())

    def test_missing_executable_or_dependency_is_blocked(self):
        for spec in [{"argv": ["{root}/missing-tool"]}, command(requires=["missing-file"])]:
            with self.subTest(spec=spec):
                _, step = self.check_run(spec, "blocked")
                self.assertIsNone(step["exit_code"])

    def test_pipeline_runs_in_order_with_separate_output(self):
        self.config["commands"]["later"] = command("print('step two')")
        self.config["pipelines"] = {"all": ["check", "later"]}
        folder, last = self.check_run(command("print('step one')"), "passed", "all")
        report = json.loads((folder / "report.json").read_text(encoding="utf8"))
        self.assertEqual([s["name"] for s in report["steps"]], ["check", "later"])
        self.assertIn("step one", (folder / report["steps"][0]["log"]).read_text())
        self.assertIn("step two", (folder / last["log"]).read_text())

    def test_pipeline_stops_on_process_failure(self):
        self.config["commands"]["later"] = command()
        self.config["pipelines"] = {"all": ["check", "later"]}
        script = "import sys; print('crashed', file=sys.stderr); sys.exit(7)"
        folder, step = self.check_run(command(script), "failed", "all")
        self.assertEqual(step["exit_code"], 7)
        self.assertIn("crashed", (folder / step["log"]).read_text())
        self.assertFalse((folder / "later").exists())

    def test_timeout(self):
        _, step = self.check_run(command("import time; time.sleep(30)", timeout=1), "failed")
        self.assertIn("timed out", step["reason"].lower())
        self.assertIsNone(step["exit_code"])

    def test_error_in_log_even_if_exit_code_is_zero(self):
        spec = command("print('Error: import failed')", fail_if_output=["ERROR:"])
        _, step = self.check_run(spec, "failed")
        self.assertEqual(step["exit_code"], 0)

    def test_missing_engine_reports_are_failures(self):
        for mode in ("unity-xml", "unreal-json"):
            with self.subTest(mode=mode):
                _, step = self.check_run(command(verify=mode), "failed")
                self.assertEqual(step["exit_code"], 0)

    def test_output_isolated_across_retries(self):
        script = """\
import os, sys
from pathlib import Path
root, out = map(Path, sys.argv[1:])
assert root == Path.cwd() == Path(os.environ['STUDIO_ROOT'])
assert out == Path(os.environ['STUDIO_OUT'])
(out / 'frame.png').write_bytes(b'evidence')
"""
        folder, step = self.check_run(command(script, "{root}", "{out}", evidence=["*.png"]), "passed")
        self.assertEqual(step["evidence"], ["check/frame.png"])
        for retry in [
            "pass",
            "import os; from pathlib import Path; (Path(os.environ['STUDIO_OUT'])/'frame.png').touch()",
        ]:
            with self.subTest(retry=retry):
                failed, latest = self.check_run(command(retry, evidence=["*.png"]), "failed")
                self.assertNotEqual(failed, folder)
                self.assertEqual(latest["evidence"], [])
                self.assertEqual((folder / "check/frame.png").read_bytes(), b"evidence")

    def verify_report(self, mode, filename, content, expected):
        script = """\
from pathlib import Path
import sys
file = Path(sys.argv[1])
file.parent.mkdir(exist_ok=True)
file.write_text(sys.argv[2], encoding='utf-8-sig')
"""
        spec = command(script, "{out}/" + filename, content, evidence=[filename], verify=mode)
        _, step = self.check_run(spec, expected)
        self.assertEqual(step["exit_code"], 0)

    def test_unity_reports(self):
        for attrs, status in [
            ('result="Passed" passed="1" failed="0"', "passed"),
            ('result="Passed" passed="0" failed="0"', "failed"),
            ('result="Passed"', "failed"),
            ('result="Failed" passed="1" failed="1"', "failed"),
            ('result="Passed" passed="1" inconclusive="1"', "failed"),
            ("malformed", "failed"),
        ]:
            with self.subTest(attrs=attrs):
                self.verify_report("unity-xml", "results.xml", f"<test-run {attrs}/>", status)

    def test_unreal_reports(self):
        for counts, status in [
            ({"succeeded": 1}, "passed"),
            ({"succeeded": 0, "succeededWithWarnings": 1}, "passed"),
            ({"succeeded": 0}, "failed"),
            ({}, "failed"),
            ({"succeeded": 1, "failed": 1}, "failed"),
            ({"succeeded": 1, "inProcess": 1}, "failed"),
            ({"succeeded": 1, "notRun": 1}, "failed"),
            ({"succeeded": True, "failed": False}, "failed"),
            ({"succeeded": 1.9}, "failed"),
        ]:
            with self.subTest(counts=counts):
                encoded = json.dumps({"failed": 0, **counts})
                self.verify_report("unreal-json", "Automation/index.json", encoded, status)
        self.verify_report("unreal-json", "Automation/index.json", "{bad", "failed")
