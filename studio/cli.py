"""Game studio CLI. No third-party Python dependencies."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from .profiles import ENGINES, discover_tools
from .runner import ConfigError, load, require_production, resolve, run
from .setup import (
    MCP_NAMES,
    approve,
    change_server,
    configure,
    empty_game,
    init_project,
    mcp_info,
    review,
)

ROOT = Path(__file__).resolve().parent.parent


def tools(root):
    found = discover_tools(root)
    local = root / ".studio/local.json"
    if local.is_file():
        data = json.loads(local.read_text(encoding="utf-8-sig"))
        allowed = {
            "STUDIO_UNITY_EDITOR",
            "STUDIO_UNREAL_EDITOR",
            "STUDIO_BLENDER",
            "STUDIO_GODOT",
        }
        if not isinstance(data, dict) or any(
            k not in allowed or not isinstance(v, str) for k, v in data.items()
        ):
            raise ConfigError(
                "Use a map of STUDIO_* engine paths in .studio/local.json."
            )
        found.update(data)
    return found


def mcp_settings(root):
    return mcp_info((root / ".codex/config.toml").read_text(encoding="utf-8-sig"))


def health(root, local):
    cfg = load(root)
    print(f"{cfg['name']}  |  {cfg['engine']}  |  {root}")
    print(
        "Workspace:",
        cfg.get("workspace", "project"),
        "| Phase:",
        cfg.get("phase", "production"),
    )
    planning = cfg.get("phase") in {"questionnaire", "review"}
    if planning:
        print(
            "Production paused. Use $new-game in this folder. No game files required yet."
        )
        if cfg.get("candidate"):
            print("Proposed engine profile:", cfg["candidate"])
        if cfg.get("revision"):
            print("Awaiting user approval of docs/Plan.md revision", cfg["revision"])
    print("Python", sys.version.split()[0], " |  Git", shutil.which("git") or "missing")
    for key in sorted(
        set(local)
        | {
            "STUDIO_GODOT",
            "STUDIO_UNREAL_EDITOR",
            "STUDIO_UNITY_EDITOR",
            "STUDIO_BLENDER",
        }
    ):
        print(
            key, "=", os.environ.get(key) or local.get(key) or "not detected (optional)"
        )
    missing = 0
    for name, spec in cfg["commands"].items():
        try:
            argv = resolve(spec, root, root / ".studio" / "preflight", local)
            print(f"  READY    {name}: {Path(argv[0]).name}")
        except ConfigError as exc:
            print(f"  BLOCKED  {name}: {exc}")
            missing += 1
    for key, steps in cfg.get("pipelines", {}).items():
        print("  " + key + " = " + " -> ".join(steps))
    if not planning and "playtest" not in cfg.get("pipelines", {}).get("verify", []):
        print("No playtest in verify. A passing check alone does not prove gameplay.")
    for rel in [
        ".codex/config.toml",
        "AGENTS.md",
        "studio/mcp_server.py",
        ".agents/skills/new-game/SKILL.md",
    ]:
        if not (root / rel).is_file():
            print("Missing", rel)
            missing += 1
    roles = []
    for path in sorted((root / ".codex/agents").glob("*.toml")):
        role = tomllib.loads(path.read_text(encoding="utf-8-sig"))
        if not all(
            role.get(key) for key in ("name", "description", "developer_instructions")
        ):
            raise ConfigError(f"Invalid agent file: {path}")
        roles.append(role["name"])
    skills = sorted(p.parent.name for p in (root / ".agents/skills").glob("*/SKILL.md"))
    print("Specialists:", ", ".join(roles))
    print("Skills:", ", ".join(skills))
    print(
        "MCP configured on:",
        ", ".join(k for k, v in mcp_settings(root).items() if v.get("enabled", True)),
    )
    if not planning:
        print(
            "Preflight checks command paths only. Run python studio.py verify to test."
        )
    return 2 if missing else 0


def probe(root):
    """Exercise read-only studio MCP tools over a fresh stdio session."""
    expected = {
        "game_studio": "studio/mcp_server.py",
        "studio_assets": "studio/asset_mcp.py",
    }
    for name, script in expected.items():

        def req(method, params, index=None):
            return json.dumps(
                {
                    "jsonrpc": "2.0",
                    "method": method,
                    "params": params,
                    **({"id": index} if index else {}),
                }
            )

        calls = [
            req(
                "initialize",
                {
                    "protocolVersion": "2025-11-25",
                    "capabilities": {},
                    "clientInfo": {"name": "studio-preflight", "version": "1"},
                },
                1,
            ),
            req("notifications/initialized", {}),
            req("tools/list", {}, 2),
        ]
        if name == "game_studio":
            for i, t in enumerate(("project_status", "latest_report"), 3):
                calls.append(req("tools/call", {"name": t, "arguments": {}}, i))
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(root / script)],
            cwd=root,
            input="\n".join(calls) + "\n",
            capture_output=True,
            text=True,
            encoding="utf8",
            timeout=15,
            check=True,
        )
        replies = {
            x.get("id"): x.get("result", {})
            for x in map(json.loads, result.stdout.splitlines())
        }
        names = {t["name"] for t in replies.get(2, {}).get("tools", [])}
        needed = set(mcp_settings(root)[name].get("enabled_tools", []))
        if (
            not names
            or not needed.issubset(names)
            or (
                name == "game_studio"
                and any(
                    not replies.get(i, {}).get("content") or replies[i].get("isError")
                    for i in (3, 4)
                )
            )
        ):
            raise ConfigError("MCP smoke check failed: " + name)
        print("PASSED", name, sorted(names))
    return 0


def worktree(root, slug):
    require_production(load(root))
    if not re.fullmatch("[a-z][a-z0-9-]{0,45}", slug):
        raise ConfigError("Use a short lowercase slug, e.g. checkpoint-ui")

    def git(*args):
        return subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, text=True, check=True
        ).stdout.strip()

    if Path(git("rev-parse", "--show-toplevel")).resolve() != root:
        raise ConfigError("Create worktrees at the Git repository root.")
    git("rev-parse", "--verify", "HEAD")
    destination = root.with_name(root.name + "--" + slug)
    if destination.exists():
        raise ConfigError("This worktree path already exists.")
    git("worktree", "add", "-b", "studio/" + slug, str(destination), "HEAD")
    print(
        f"Created {destination} from committed HEAD. Existing uncommitted edits stay here."
    )
    print(
        "Run tests in that worktree, then integrate in the lead checkout. Use separate editor instances."
    )


def cli():
    parser = argparse.ArgumentParser(
        description="Codex game studio • run from the project root."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="Inspect installed tools and required paths")
    verify = commands.add_parser(
        "verify", help="Run the configured verification pipeline"
    )
    verify.add_argument(
        "--require-playtest",
        action="store_true",
        help="Require a playtest step with declared evidence in the verification pipeline",
    )
    latest = commands.add_parser("latest", help="Show the most recent local result")
    latest.add_argument(
        "--short",
        action="store_true",
        help="Summarize steps, failures and evidence gaps",
    )
    commands.add_parser("run", help="Run a named command or pipeline").add_argument(
        "name"
    )
    commands.add_parser(
        "worktree", help="Create an isolated branch and checkout from HEAD"
    ).add_argument("slug")
    commands.add_parser(
        "new", help="Interactive project setup for Windows or a terminal"
    )
    commands.add_parser("brief", help="Compact project handoff and latest check gaps")
    roadmap = commands.add_parser("roadmap", help="Check plan coverage or show a single milestone")
    roadmap.add_argument("milestone", nargs="?", help="Milestone ID such as M25")
    commands.add_parser("tasks", help="List active assignments in the lead checkout")
    for action in ("claim", "release"):
        assignment = commands.add_parser(
            action, help=f"{action.title()} a task in the lead checkout"
        )
        assignment.add_argument("task")
        assignment.add_argument("owner")
    init = commands.add_parser(
        "init", help="Copy the workflow into a different game project"
    )
    init.add_argument("path", type=Path)
    init.add_argument("--engine", choices=(*ENGINES, "auto", "demo"), default="auto")
    init.add_argument(
        "--new-game",
        action="store_true",
        help="Start planning even with reference files present",
    )
    init.add_argument(
        "--merge-instructions",
        action="store_true",
        help="Append to an existing AGENTS.md only",
    )
    init.add_argument(
        "--no-git", action="store_true", help="Skip initializing a new Git repository"
    )
    setup = commands.add_parser(
        "configure", help="Back up studio.json then regenerate the engine profile"
    )
    setup.add_argument("--engine", choices=(*ENGINES, "auto"), default="auto")
    plan = commands.add_parser(
        "review", help="Submit docs/Plan.md for the user's review"
    )
    plan.add_argument("--engine", choices=ENGINES, required=True)
    consent = commands.add_parser(
        "approve", help="Record the user's explicit approval of a presented plan"
    )
    consent.add_argument(
        "revision", help="Exact revision shown to and approved by the user"
    )
    mcp = commands.add_parser("mcp", help="Manage this project's optional MCP servers")
    mcp.add_argument("action", choices=("list", "enable", "disable", "test"))
    mcp.add_argument("server", choices=MCP_NAMES, nargs="?")
    mcp.add_argument("--port", type=int)
    return parser


def main():
    args = cli().parse_args()
    root = ROOT
    try:
        if args.command in ("brief", "tasks", "claim", "release"):
            import sqlite3

            from . import desk

            try:
                if args.command == "brief":
                    print(desk.brief(root))
                elif (root / "tools/flow.py").is_file():
                    raise ConfigError("Use python tools/flow.py status and Beads for assignments.")
                elif args.command == "tasks":
                    for key, owner in desk.claims(root):
                        print(key, owner)
                else:
                    desk.task(root, args.command, args.task, args.owner)
                    print(args.command, args.task, args.owner)
            except sqlite3.Error as error:
                raise ConfigError(
                    f"Could not access local task board: {error}"
                ) from error
            return 0
        if args.command == "new":
            if load(root).get("workspace") != "template":
                raise ConfigError(
                    "Already initialized. Open this folder in Codex and use $new-game."
                )
            print(
                "New studio project\nAn empty folder starts with engine-independent setup."
            )
            dest = (
                input("Destination folder outside this template (blank to cancel): ")
                .strip()
                .strip('"')
            )
            if not dest:
                return 0
            args.path = Path(dest).expanduser()
            args.engine = "auto"
            args.new_game = False
            if args.path.is_dir() and not empty_game(args.path):
                mode = (
                    input(
                        "Folder has files. New game with references or adopt an existing game [new/adopt]? "
                    )
                    .strip()
                    .lower()
                )
                if mode not in {"new", "adopt"}:
                    raise ConfigError("No files written. Choose new or adopt.")
                args.new_game = mode == "new"
                if not args.new_game:
                    args.engine = (
                        input(
                            "Engine [auto / unreal / unity / godot / blender / web / custom]: "
                        )
                        .strip()
                        .lower()
                        or "auto"
                    )
            args.command = "init"
            args.merge_instructions = False
            args.no_git = False
        if args.command == "init":
            target = args.path.resolve()
            config = init_project(
                root,
                target,
                args.engine,
                args.merge_instructions,
                not args.no_git,
                args.new_game,
            )
            print("Open this project in Codex:", target)
            if config.get("phase") == "questionnaire":
                print(
                    "Open a Director chat with $new-game to finish setup first. See START HERE.md."
                )
                print(
                    "Your approval is required before production. No engine has been selected."
                )
            else:
                print(
                    "Engine:",
                    config["engine"],
                    "| Run python studio.py doctor. See docs/Studio.md.",
                )
        elif args.command == "roadmap":
            from . import roadmap

            print(roadmap.parse(roadmap.plan_text(root)).view(args.milestone))
        elif args.command == "review":
            print(
                "Plan revision:", review(root, args.engine), "| Profile:", args.engine
            )
            print(
                "Present docs/Game_Master_Plan.md and wait for explicit user approval. Production is paused."
            )
        elif args.command == "approve":
            print(
                "Approved plan recorded. Profile:",
                approve(root, args.revision)["engine"],
            )
            print(
                "Continue with $engine-setup in this folder. Engine files and tests still need setup."
            )
        elif args.command == "configure":
            print("Configured:", configure(root, args.engine)["engine"])
        elif args.command == "doctor":
            return health(root, tools(root))
        elif args.command == "worktree":
            worktree(root, args.slug)
        elif args.command == "mcp":
            if args.action == "list":
                for name, entry in mcp_settings(root).items():
                    print(
                        "on " if entry.get("enabled", True) else "off",
                        name,
                        entry.get("url", entry.get("command", "")),
                    )
            elif args.action == "test":
                return probe(root)
            else:
                if not args.server:
                    raise ConfigError(
                        "Specify the server name. Run python studio.py mcp list."
                    )
                change_server(root, args.server, args.action == "enable", args.port)
                print(
                    "Project updated. Start a new Codex chat in this project to reload tools."
                )
        elif args.command == "latest":
            path = root / ".studio/latest.json"
            if not path.is_file():
                raise ConfigError(
                    "No completed check yet. Run python studio.py verify."
                )
            if args.short:
                from .desk import report_summary

                print("\n".join(report_summary(root)))
            else:
                print(path.read_text(encoding="utf8"))
        else:
            cfg = load(root)
            target = "verify" if args.command == "verify" else args.name
            if target == "verify":
                from .desk import preferences

                require_production(cfg)
                strict = (
                    getattr(args, "require_playtest", False)
                    or preferences(root).get("Playtest evidence")
                    == "Every verification"
                )
                if strict and (
                    "playtest" not in cfg.get("pipelines", {}).get("verify", [])
                    or not cfg["commands"].get("playtest", {}).get("evidence")
                ):
                    raise ConfigError(
                        "Add a playtest step with required evidence to verify. See docs/Runner.md."
                    )
            return run(
                root,
                cfg,
                target,
                tools(root),
            )
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print("Studio:", e, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Cancelled. The previous completed report is unchanged.", file=sys.stderr)
        return 130
    return 0
