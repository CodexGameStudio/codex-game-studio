"""Exercise the one-window launcher without opening a real browser or chat."""

import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import launcher
from studio.desk import DEFAULTS, EDITABLE
from studio.runner import load, write_json


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.folder = self.enterContext(tempfile.TemporaryDirectory())
        self.server = self.enterContext(launcher.StudioServer())
        thread = threading.Thread(
            target=self.server.serve_forever,
            kwargs={"poll_interval": 0.05},
            daemon=True,
        )
        thread.start()
        self.addCleanup(thread.join, 5)
        self.addCleanup(self.server.shutdown)

    def request(self, method, route, body=None, **overrides):
        headers = {
            "Host": self.server.host,
            "Origin": self.server.origin,
            "X-Studio-Token": self.server.token,
            "Content-Type": "application/json",
        }
        headers.update(overrides)
        connection = http.client.HTTPConnection(
            "127.0.0.1", self.server.server_port, timeout=5
        )
        try:
            connection.request(method, route, body, headers)
            response = connection.getresponse()
            data = response.read()
            return response.status, data, response.headers
        finally:
            connection.close()

    def post(self, **fields):
        status, data, _ = self.request("POST", "/api", json.dumps(fields))
        return status, json.loads(data)

    def test_security(self):
        for route in ("/launcher.py", "/site/../launcher.py", "/.git/config"):
            self.assertEqual(self.request("GET", route)[0], 404)
        self.assertEqual(self.request("GET", "/", Host="example.test")[0], 403)
        self.assertEqual(
            self.request("POST", "/api", "", Origin="https://example.test")[0], 403
        )
        self.assertEqual(
            self.request("POST", "/api", "", **{"X-Studio-Token": ""})[0], 403
        )
        self.assertEqual(
            self.request("POST", "/api", "", **{"Content-Type": "text/plain"})[0], 415
        )
        self.assertEqual(
            self.request("POST", "/api", "", **{"Content-Length": "800001"})[0], 413
        )
        self.assertEqual(self.request("POST", "/api", "[1]")[0], 400)

    def test_hello_and_folder_picker(self):
        self.assertEqual(self.post(action="hello")[1]["choices"], DEFAULTS)
        with patch("launcher.pick_folder", return_value=self.folder):
            self.assertEqual(self.post(action="browse"), (200, {"parent": self.folder}))
        with patch("launcher.pick_folder", return_value=""):
            self.assertEqual(self.post(action="open"), (200, {}))

    def test_create_and_resume_without_approval(self):
        fields = {
            "parent": self.folder,
            "name": "Shore & stars",
            "idea": "Explore a 星lit coast",
            "choices": {**DEFAULTS, "Engine": "Unity"},
            "openChat": True,
        }
        with patch("launcher.launch") as launch:
            status, out = self.post(action="save", **fields)
        self.assertEqual(status, 200, out)
        root = Path(out["path"])
        self.assertEqual(out["phase"], "questionnaire")
        self.assertEqual(out["idea"], fields["idea"])
        self.assertEqual(out["chatTitle"], f"{root.name} - Studio Director")
        uri = parse_qs(urlsplit(launch.call_args.args[0]).query)
        self.assertEqual(uri["path"], [str(root)])
        self.assertIn(fields["idea"], uri["prompt"][0])
        self.assertEqual(load(root)["candidate"], "unity")
        self.assertTrue((root / "studio.json").is_file())

        before = (root / ".codex/config.toml").read_bytes()
        config = load(root)
        config.update(phase="review", revision="abc")
        write_json(root / "studio.json", config)
        changed = {
            **fields["choices"],
            "Engine": "Godot",
            "Reports": "Explain as we go",
        }
        with patch("launcher.launch", side_effect=OSError):
            fields.update(choices=changed)
            status, out = self.post(action="save", **fields)
        self.assertEqual(status, 200, out)
        self.assertIn("could not open", out["warning"])
        self.assertEqual(out["phase"], "review")
        self.assertEqual(out["choices"]["Engine"], "Unity")
        if "Reports" in EDITABLE:
            self.assertEqual(out["choices"]["Reports"], "Explain as we go")
        self.assertIn("wait for explicit approval", out["draft"].lower())
        self.assertEqual((root / ".codex/config.toml").read_bytes(), before)
        self.assertEqual(load(root)["revision"], "abc")
        self.assertEqual(self.post(action="refresh")[1]["path"], str(root))
        with patch("launcher.pick_folder", return_value=str(root)):
            self.assertEqual(self.post(action="open")[1]["path"], str(root))

    def test_stale_project_and_phase_never_open_a_different_draft(self):
        fields = {"parent": self.folder, "name": "Tide", "choices": DEFAULTS}
        status, game = self.post(action="save", **fields)
        self.assertEqual(status, 200)
        self.assertEqual(self.post(action="hello")[1]["path"], game["path"])
        with patch("launcher.launch") as launch:
            for stale in [{"path": ""}, {"phase": "production"}]:
                status, _ = self.post(action="save", openChat=True, **fields, **stale)
                self.assertEqual(status, 400)
            launch.assert_not_called()

    def test_visual_direction_persists_and_freezes_with_review(self):
        settings = {**DEFAULTS, "View": "2D top-down", "Art style": "Custom"}
        fields = {
            "parent": self.folder,
            "name": "Night",
            "choices": settings,
            "visuals": "Dark ink and red lights",
        }
        code, out = self.post(action="save", **fields)
        self.assertEqual(code, 200, out)
        self.assertIn("2D top-down", out["draft"])
        self.assertIn(fields["visuals"], out["draft"])
        self.assertEqual(self.post(action="refresh")[1]["visuals"], fields["visuals"])
        root = Path(out["path"])
        write_json(root / "studio.json", {**load(root), "phase": "review"})
        code, out = self.post(action="save", choices=DEFAULTS, visuals="ignore")
        self.assertEqual(code, 200)
        self.assertEqual(out["choices"]["View"], "2D top-down")
        self.assertNotIn("ignore", out["draft"])
        self.assertEqual(
            json.loads((root / ".studio/visual-notes.json").read_text()),
            fields["visuals"],
        )

    def test_static_assets_and_handoff(self):
        for route in launcher.STATIC_ROUTES:
            status, data, headers = self.request("GET", route)
            self.assertEqual(status, 200, route)
            self.assertTrue(data)
            self.assertNotIn(self.server.token.encode(), data)
            self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
        with (
            patch("launcher.StudioServer") as factory,
            patch("launcher.webbrowser.open", return_value=True) as opener,
        ):
            instance = factory.return_value.__enter__.return_value
            instance.origin = self.server.origin
            instance.token = self.server.token
            instance.last_active = float("-inf")
            launcher.main()
            opener.assert_called_once_with(
                self.server.origin + "/#" + self.server.token, new=2
            )
