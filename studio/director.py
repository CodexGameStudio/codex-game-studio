"""Local Codex Director binding shared by a repository's worktrees."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys


def binding_path(root):
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=root, capture_output=True, text=True, timeout=3, check=True,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError("Director binding requires this game's Git checkout.") from error
    return Path(result.stdout.strip()) / "studio-director.sqlite3"


def valid_thread(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{16,128}", value)


def current_thread():
    return os.environ.get("CODEX_THREAD_ID")


def registered_thread(root):
    path = binding_path(root)
    if not path.is_file():
        return None
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
        result = db.execute("SELECT thread FROM director WHERE singleton = 1").fetchone()
    return result[0] if result else None


def require_director(root):
    if not valid_thread(current_thread()):
        raise ValueError("This operation needs the registered Director's local Codex thread.")
    owner = registered_thread(root)
    if owner is None:
        raise ValueError("The appointed Director must register from its Codex thread first.")
    if owner != current_thread():
        raise ValueError("This thread is outside the project's Director binding.")


def set_director(root, successor=None):
    thread = current_thread()
    if not valid_thread(thread):
        raise ValueError("No usable Codex thread identity is available from this host.")
    if successor is not None and not valid_thread(successor):
        raise ValueError("A valid successor Codex thread ID is required.")
    with closing(sqlite3.connect(binding_path(root), timeout=2)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS director "
            "(singleton INTEGER PRIMARY KEY CHECK (singleton = 1), thread TEXT NOT NULL)"
        )
        owner = db.execute("SELECT thread FROM director WHERE singleton = 1").fetchone()
        if owner and owner[0] != thread:
            raise ValueError("Another Codex thread is already registered as Director.")
        if successor is not None and owner is None:
            raise ValueError("Only the registered Director can hand over the project.")
        db.execute(
            "INSERT INTO director(singleton, thread) VALUES(1, ?) "
            "ON CONFLICT(singleton) DO UPDATE SET thread = excluded.thread",
            (successor or thread,),
        )


def hook_context(payload, root):
    event = payload.get("hook_event_name")
    if event == "SubagentStart":
        message = (
            "You are a worker. Use the assigned checkout and scope. Deliver the task with "
            "focused evidence. For an implementation assignment, submit from its assigned "
            "worktree with python tools/flow.py submit."
        )
    elif event == "SessionStart" and (root / "studio.json").is_file():
        try:
            config = json.loads((root / "studio.json").read_text(encoding="utf-8-sig"))
            if config.get("workspace") != "project":
                return None
            thread = current_thread()
            owner = registered_thread(root)
        except (OSError, ValueError, sqlite3.Error):
            return None
        phase = {
            "questionnaire": "discussion",
            "review": "master plan review",
            "production": "build within the current approved scope",
        }.get(config.get("phase"), "check studio.json")
        role = "Director role unverified"
        if owner and valid_thread(thread):
            role = "Registered Director" if owner == thread else "Outside Director binding"
        message = f"Studio phase: {phase}. {role}. Read the local AGENTS.md for the current workflow."
    else:
        return None
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": message}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("register", "status", "handover", "hook"))
    parser.add_argument("successor", nargs="?")
    args = parser.parse_args()
    if (args.action == "handover") != (args.successor is not None):
        parser.error("handover requires a successor thread ID")
    root = Path(__file__).resolve().parent.parent
    try:
        if args.action == "hook":
            response = hook_context(json.load(sys.stdin), root)
            if response:
                print(json.dumps(response))
            return 0
        config = json.loads((root / "studio.json").read_text(encoding="utf-8-sig"))
        if config.get("workspace") != "project":
            raise ValueError("Register the Director in the installed game checkout.")
        if args.action == "register":
            set_director(root)
            require_director(root)
        elif args.action == "handover":
            set_director(root, args.successor)
            print("Director handover recorded.")
            return 0
        require_director(root)
        print("This thread is the registered Director.")
        return 0
    except (OSError, ValueError, sqlite3.Error) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
