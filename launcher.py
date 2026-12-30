"""Desktop launcher. Run from a trusted extracted template, never from a selected game's code."""

import json
import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import quote, urlencode

from studio.desk import (
    DEFAULTS,
    EDITABLE,
    OPTIONS,
    brief,
    local,
    preferences,
    prompt,
    save_preferences,
)
from studio.runner import ConfigError, load, write_json
from studio.setup import init_project

ROOT = Path(__file__).resolve().parent
PROFILES = {
    "Unity": "unity",
    "Godot": "godot",
    "Unreal Engine": "unreal",
    "Web": "web",
    "Other": "custom",
}


def create(parent, name, choices):
    name = name.strip()
    if not parent.is_absolute() or not parent.is_dir():
        raise ConfigError("Choose an existing parent folder with Browse.")
    if (
        not name
        or name in (".", "..")
        or name[-1] == "."
        or len(name) > 90
        or any(ch in '<>:"/\\|?*' or ord(ch) < 32 for ch in name)
    ):
        raise ConfigError(
            "Enter a short folder name, without slashes or special path characters."
        )
    target = parent.resolve() / name
    if target.exists() or target.is_symlink():
        raise ConfigError(
            "That name is taken. Choose another name or use Open project."
        )
    init_project(
        ROOT,
        target,
        PROFILES.get(choices["Engine"], "auto"),
        with_git=True,
        allow_subagents=choices["Team"] in ("Specialists as needed", "Hybrid"),
    )
    return target


def chat_link(game, message):
    def link(body):
        return "codex://new?" + urlencode(
            {"path": str(game.resolve()), "prompt": body}, quote_via=quote
        )

    uri = link(message)
    if len(uri) <= 1900:
        return uri
    # Preserve long/Unicode ideas without relying on OS URL length limits.
    folder = local(game, "draft.txt").parent
    folder.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        prefix="idea-",
        suffix=".txt",
        dir=folder,
        delete=False,
        encoding="utf8",
    ) as draft:
        draft.write(message)
    prefix = "$new-game " if message.startswith("$new-game") else ""
    return link(
        prefix
        + "Read my full request in .studio/"
        + Path(draft.name).name
        + ". Preserve existing approvals and stay within scope."
    )


def launch(uri):
    if sys.platform == "win32":
        os.startfile(uri)
    else:
        opener = shutil.which("open" if sys.platform == "darwin" else "xdg-open")
        if not opener:
            raise ConfigError("No link handler found. Use Copy prompt instead.")
        subprocess.run([opener, uri], check=True, timeout=10)


IDLE_SECONDS = 900
REQUEST_LIMIT = 131_072
STATIC_ROUTES = {
    "/": ("site/setup.html", "text/html; charset=utf-8"),
    "/site/setup.js": ("site/setup.js", "text/javascript; charset=utf-8"),
    "/site/setup.css": ("site/setup.css", "text/css; charset=utf-8"),
    "/site/controller.svg": ("site/controller.svg", "image/svg+xml"),
    "/site/dusk.png": ("site/dusk.png", "image/png"),
    "/site/options.js": ("site/options.js", "text/javascript; charset=utf-8"),
}
POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
    "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


def pick_folder(title):
    try:
        import tkinter as tk
        from tkinter import filedialog
    except ImportError as error:
        raise ConfigError(
            "Install Python with Tk to use Browse. You can type the folder path."
        ) from error
    try:
        dialog = tk.Tk()
        dialog.withdraw()
        dialog.attributes("-topmost", True)
        try:
            return filedialog.askdirectory(title=title, parent=dialog, mustexist=True)
        finally:
            dialog.destroy()
    except tk.TclError as error:
        raise ConfigError(
            "Folder picker unavailable. Type the folder path instead."
        ) from error


class StudioSession:
    def __init__(self):
        self.game = None

    def project(self, game):
        cfg = load(game)
        if cfg.get("workspace") != "project":
            raise ConfigError(
                "Choose an existing studio game folder containing studio.json."
            )
        phase = cfg.get("phase", "production")
        stored_choices = preferences(game)
        choices = {**DEFAULTS, **stored_choices}
        if not stored_choices and (candidate := cfg.get("candidate")):
            choices["Engine"] = next(
                (label for label, engine in PROFILES.items() if engine == candidate),
                choices["Engine"],
            )
        idea = ""
        visuals = ""
        if phase == "questionnaire":
            path = local(game, "launcher-idea.json")
            if path.is_file():
                idea = json.loads(path.read_text(encoding="utf8"))
                if not isinstance(idea, str):
                    raise ConfigError("The saved game idea is not text.")
            notes = local(game, "visual-notes.json")
            if notes.is_file():
                visuals = json.loads(notes.read_text(encoding="utf8"))
                if not isinstance(visuals, str):
                    raise ConfigError("The saved visual direction is not text.")
        message = prompt(choices, idea, phase, visuals)
        if phase == "production" and not (game / "studio/desk.py").is_file():
            message = message.replace(
                "current studio brief", "project notes in docs/Project.md"
            )
        return {
            "path": str(game),
            "parent": str(game.parent),
            "name": game.name,
            "phase": phase,
            "idea": idea,
            "visuals": visuals,
            "choices": choices,
            "brief": brief(game),
            "draft": message,
            "chatTitle": f"{game.name} - Studio Director",
        }

    def save(self, fields):
        choices = fields.get("choices")
        if (
            not isinstance(choices, dict)
            or choices.keys() != OPTIONS.keys()
            or any(
                not isinstance(value, str) or value not in OPTIONS[key]
                for key, value in choices.items()
            )
        ):
            raise ConfigError("Choose one of the available values for each setting.")
        idea = fields.get("idea", "")
        visuals = fields.get("visuals", "")
        if not isinstance(visuals, str) or len(visuals) > 1500:
            raise ConfigError("Enter up to 1,500 characters for your visual direction.")
        open_chat = fields.get("openChat", False)
        if not isinstance(idea, str) or not isinstance(open_chat, bool):
            raise ConfigError(
                "Enter a game idea as text and select whether to open Codex."
            )
        if self.game is None:
            if fields.get("path"):
                raise ConfigError("Open the game project again.")
            parent, name = fields.get("parent"), fields.get("name")
            if not isinstance(parent, str) or not isinstance(name, str):
                raise ConfigError("Enter a parent folder and game name.")
            self.game = create(Path(parent).expanduser(), name, choices)
        elif fields.get("path", str(self.game)) != str(self.game):
            raise ConfigError(
                "The open project changed. Refresh this tab before saving."
            )
        previous = self.project(self.game)
        if fields.get("phase", previous["phase"]) != previous["phase"]:
            raise ConfigError(
                "The project phase changed. Refresh the brief and review the draft again."
            )
        if previous["phase"] != "questionnaire":
            for key in OPTIONS:
                if key not in EDITABLE:
                    choices[key] = previous["choices"][key]
        if (
            previous["phase"] == "questionnaire"
            and choices["Engine"] != "Help me choose"
        ):
            choices["Destination"] = DEFAULTS["Destination"]
        save_preferences(self.game, choices)
        if previous["phase"] == "questionnaire":
            write_json(local(self.game, "launcher-idea.json"), idea.strip())
            notes = local(self.game, "visual-notes.json")
            if visuals.strip() or notes.exists():
                write_json(notes, visuals.strip())
        result = self.project(self.game)
        if open_chat:
            try:
                launch(chat_link(self.game, result["draft"]))
            except (OSError, ValueError, subprocess.SubprocessError):
                result["warning"] = (
                    "Your project is saved. Codex could not open automatically. "
                    "Use Copy prompt and open the folder in Codex."
                )
        return result

    def dispatch(self, fields):
        action = fields.get("action")
        if action == "hello":
            if self.game is not None:
                return self.project(self.game)
            return {"parent": str(Path.home()), "choices": DEFAULTS}
        if action == "ping":
            return {}
        if action == "browse":
            folder = pick_folder("Choose where to create your game folder")
            return {"parent": folder} if folder else {}
        if action == "open":
            folder = pick_folder("Open an existing Codex Game Studio project")
            if not folder:
                return {}
            game = Path(folder).resolve()
            result = self.project(game)
            self.game = game
            return result
        if action == "refresh":
            return self.project(self.game) if self.game is not None else {}
        if action == "save":
            return self.save(fields)
        raise ConfigError("Unknown studio action.")


class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # The launcher may process game ideas. Keep request data out of access logs.
        return

    def respond(self, status, body, mime="application/json; charset=utf-8"):
        if isinstance(body, dict):
            body = json.dumps(body).encode("utf8")
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", POLICY)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def check_host(self):
        return self.headers.get_all("Host") == [self.server.host]

    def do_GET(self):
        if not self.check_host():
            self.respond(403, {"error": "Open the launcher from its local address."})
            return
        route = STATIC_ROUTES.get(self.path)
        if route is None:
            self.respond(404, {"error": "Page unavailable."})
            return
        filename, mime = route
        try:
            body = (ROOT / filename).read_bytes()
        except OSError:
            self.respond(
                404,
                {"error": "Launcher files are missing. Extract the complete release."},
            )
            return
        self.respond(200, body, mime)

    def do_POST(self):
        if self.path != "/api":
            self.respond(404, {"error": "Page unavailable."})
            return
        raw_token = self.headers.get("X-Studio-Token", "").encode("utf8")
        if (
            not self.check_host()
            or self.headers.get_all("Origin") != [self.server.origin]
            or not secrets.compare_digest(raw_token, self.server.token.encode("ascii"))
        ):
            self.respond(403, {"error": "Reopen Studio Launcher to reconnect."})
            return
        if self.headers.get_content_type() != "application/json":
            self.respond(415, {"error": "Send a JSON request."})
            return
        try:
            length = int(self.headers["Content-Length"])
        except (ValueError, TypeError):
            length = -1
        if not 1 <= length <= REQUEST_LIMIT:
            self.respond(413, {"error": "The request is empty or too large."})
            return
        self.server.last_active = time.monotonic()
        try:
            fields = json.loads(self.rfile.read(length))
            if not isinstance(fields, dict):
                raise ConfigError("Send a JSON object.")
            response = self.server.session.dispatch(fields)
        except (json.JSONDecodeError, UnicodeError):
            self.respond(
                400, {"error": "The project or request contains invalid text."}
            )
        except (
            OSError,
            ValueError,
            TypeError,
            sqlite3.Error,
            subprocess.SubprocessError,
        ) as error:
            self.respond(400, {"error": str(error)})
        else:
            self.respond(200, response)
        finally:
            self.server.last_active = time.monotonic()


class StudioServer(HTTPServer):
    timeout = 1

    def __init__(self):
        super().__init__(("127.0.0.1", 0), StudioHandler)
        self.host = f"127.0.0.1:{self.server_port}"
        self.origin = f"http://{self.host}"
        self.token = secrets.token_urlsafe(32)
        self.last_active = time.monotonic()
        self.session = StudioSession()

    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(3)
        return connection, address

    def handle_error(self, *args):
        # Follow normal client-disconnect behavior without a traceback.
        return


def main():
    with StudioServer() as server:
        url = f"{server.origin}/#{server.token}"
        if not webbrowser.open(url, new=2):
            raise ConfigError("Could not open your default browser.")
        while time.monotonic() - server.last_active < IDLE_SECONDS:
            server.handle_request()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (ConfigError, OSError) as error:
        sys.exit(str(error))
