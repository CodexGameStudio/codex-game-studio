import base64
import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from studio import mcp_server as mcp


class StudioMCPTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.enterContext(patch.object(mcp, "ROOT", self.root))
        self.config = {
            "engine": "web",
            "name": "My game",
            "commands": {"play": {"argv": ["never-print-this"]}},
            "pipelines": {"all": ["play"]},
        }
        (self.root / "studio.json").write_text(json.dumps(self.config))
        self.run_dir = self.root / ".studio" / "runs" / "a-123"
        self.run_dir.mkdir(parents=True)
        self.log = self.run_dir / "run.log"
        self.log.write_text("token=private\nfinal result", encoding="utf-8")
        self.report = {
            "run_id": "a-123",
            "engine": "web",
            "status": "passed",
            "steps": [
                {
                    "name": "play",
                    "log": "run.log",
                    "evidence": ["screen.png"],
                    "status": "passed",
                    "extra": "private",
                }
            ],
        }

    def publish(self):
        data = json.dumps(self.report)
        (self.run_dir / "report.json").write_text(data)
        (self.root / ".studio" / "latest.json").write_text(data)

    def test_status_includes_phase_and_revision_without_reading_plan(self):
        config = {
            "name": "New",
            "workspace": "project",
            "phase": "review",
            "engine": "undecided",
            "candidate": "godot",
            "revision": "0123456",
            "commands": {},
            "pipelines": {},
        }
        (self.root / "studio.json").write_text(json.dumps(config))
        result = mcp.project_status()
        self.assertEqual(result, {**config, "commands": [], "pipelines": []})

    def test_legacy_stdio(self):
        script = self.root / "studio" / "mcp_server.py"
        script.parent.mkdir()
        shutil.copyfile(mcp.__file__, script)
        requests = [
            {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
            {"method": "notifications/initialized"},
            {"id": 2, "method": "ping"},
            {"id": 3, "method": "tools/list"},
            {"id": 4, "method": "tools/call", "params": {"name": "project_status"}},
            {"id": 5, "method": "tools/call", "params": {"name": "unknown"}},
        ]
        messages = "invalid\n" + "\n".join(json.dumps({"jsonrpc": "2.0", **r}) for r in requests)
        proc = subprocess.run(
            [sys.executable, "-I", "-B", str(script)],
            input=messages + "\n",
            text=True,
            capture_output=True,
            timeout=10,
            check=True,
        )
        replies = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual([r["id"] for r in replies], [None, 1, 2, 3, 4, 5])
        self.assertEqual(replies[0]["error"]["code"], -32700)
        self.assertEqual(replies[1]["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual(replies[2]["result"], {})
        self.assertEqual(len(replies[3]["result"]["tools"]), 3)
        self.assertIn("My game", replies[4]["result"]["content"][0]["text"])
        self.assertNotIn("never-print-this", proc.stdout)
        self.assertEqual(replies[5]["error"]["code"], -32602)

    def test_modern_discovery_and_errors(self):
        server = mcp.Server()
        meta = {mcp.PREFIX + "protocolVersion": "2026-07-28", mcp.PREFIX + "clientCapabilities": {}}
        req = {"jsonrpc": "2.0", "id": "test", "params": {"_meta": meta}}
        for method in ["server/discover", "tools/list", "ping", "tools/call"]:
            if method == "tools/call":
                req["params"]["name"] = "latest_report"
            result = server.request({**req, "method": method})["result"]
            self.assertEqual(result["resultType"], "complete")
            if method in {"server/discover", "tools/list"}:
                self.assertGreaterEqual(result["ttlMs"], 0)
                self.assertIn("cacheScope", result)
        self.assertIn("no_report", result["content"][0]["text"])
        meta[mcp.PREFIX + "protocolVersion"] = "2099-01-01"
        bad = server.request({**req, "method": "ping"})
        self.assertEqual(bad["error"]["code"], -32022)

    def test_limited_report_and_evidence(self):
        self.publish()
        summary = mcp.latest_report()
        self.assertEqual(summary["steps"][0]["log"], "run.log")
        self.assertNotIn("private", json.dumps(summary))
        self.assertNotIn("private", mcp.read_evidence({"path": "run.log"})["text"])
        self.assertEqual(mcp.read_evidence({"path": "run.log", "max_chars": 6})["text"], "result")
        png = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/w8AAwMCAO+/a+wAAAAASUVORK5CYII="
        )
        (self.run_dir / "screen.png").write_bytes(png)
        result = mcp.read_evidence({"path": "screen.png", "run_id": "a-123"})
        self.assertEqual(result["mimeType"], "image/png")
        self.assertEqual(base64.b64decode(result["data"]), png)
        with patch.object(mcp, "MAX_IMAGE", 5):
            self.assertTrue(mcp.call_tool("read_evidence", {"path": "screen.png"})["isError"])

    def test_bad_artifacts_and_malformed_parameters(self):
        (self.run_dir / "unlisted.txt").write_text("hidden")
        (self.run_dir / "screen.png").write_text("not an image")
        self.report["steps"][0]["evidence"] += ["../../studio.json", "run.log:stream", "nul.txt"]
        self.publish()
        for path in [
            "../../studio.json",
            "unlisted.txt",
            "C:/game",
            "run.log:stream",
            "NUL.txt",
            "nul.txt",
            "screen.png",
            "report.json",
            "/file.txt",
            "",
        ]:
            with self.subTest(path=path):
                self.assertTrue(mcp.call_tool("read_evidence", {"path": path})["isError"])
        for extras in [
            {"max_chars": 0},
            {"max_chars": True},
            {"max_chars": 8001},
            {"run_id": "../a-123"},
            {"unexpected": "value"},
        ]:
            self.assertTrue(mcp.call_tool("read_evidence", {"path": "run.log", **extras})["isError"])
        self.assertTrue(mcp.call_tool("project_status", {"show_secrets": True})["isError"])

    def test_link_rejected(self):
        self.publish()
        os.link(self.log, self.root / "other.txt")
        self.assertTrue(mcp.call_tool("read_evidence", {"path": "run.log"})["isError"])


if __name__ == "__main__":
    unittest.main()
