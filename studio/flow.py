"""Local studio setup and dashboard/CLI entry points."""

from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

from . import beads, coordination, impact
from .runner import ConfigError, load, write_json


def output(root):
    path = root / ".studio/flow"
    path.mkdir(parents=True, exist_ok=True)
    return path


def store(root, value):
    write_json(output(root) / "impact.json", value)
    return value


def setup(root, install):
    if root != beads.primary(root):
        raise ConfigError("Run setup in the primary checkout.")
    if install:
        if not (root / "node_modules/nx/package.json").is_file():
            npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
            if not npm:
                raise ConfigError("Install supported Node.js and npm before running setup.")
            subprocess.run([npm, "ci", "--no-audit", "--no-fund"], cwd=root, check=True)
        beads.provision(root)
    if not (root / "node_modules/nx/package.json").is_file():
        raise ConfigError("Install the locked Nx version with npm ci or rerun setup.")
    beads.init(root)
    beads.rows(root, "ready")
    config = load(root)
    probe = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=root, capture_output=True)
    if probe.returncode and config.get("workspace") == "project":
        install_list = root / ".studio/installed.json"
        if not install_list.is_file():
            raise ConfigError("Commit your existing project baseline, then rerun setup.")
        paths = json.loads(install_list.read_text(encoding="utf8"))
        beads.git(root, "var", "GIT_AUTHOR_IDENT")
        if beads.git(root, "diff", "--cached", "--name-only"):
            raise ConfigError("Existing staged work needs its own baseline commit before setup.")
        beads.git(root, "--literal-pathspecs", "add", "--", *paths)
        beads.git(root, "commit", "-m", "Install Codex Game Studio")
    graph = impact.system_graph(root)
    if graph["warnings"]:
        raise ConfigError(" ".join(graph["warnings"]))
    print("Setup verified. Beads queue and Nx graph are accessible in this checkout.")


def optional(path):
    return json.loads(path.read_text(encoding="utf8")) if path.is_file() else {}


def queue(root):
    if not (root / ".beads/metadata.json").is_file():
        return [], set(), "Not initialized. Run python tools/flow.py setup."
    return beads.call(root, "list", "--all", "--limit", "0", readonly=True) or [], {
        row["id"] for row in beads.rows(root, "ready")
    }, ""


def status(root):
    main = beads.primary(root)
    try:
        tasks, ready, note = queue(main)
    except (ConfigError, OSError, subprocess.SubprocessError) as error:
        tasks, ready, note = [], set(), str(error)
    buckets = {key: [] for key in ("Active", "Ready", "Blocked", "Open")}
    for row in tasks:
        state = row["status"]
        if state in {"closed", "tombstone"}:
            continue
        if state in {"in_progress", "hooked"}:
            category = "Active"
        elif state == "blocked" or (state == "open" and row["id"] not in ready):
            category = "Blocked"
        else:
            category = "Ready" if row["id"] in ready and "approved" in (row.get("labels") or []) else "Open"
        buckets[category].append(row)
    if note:
        print("Beads:", note)
    with coordination.reservations(main) as (_, active):
        for category, rows in buckets.items():
            print(f"{category} ({len(rows)})")
            for row in rows:
                receipt = active.get(row["id"], {})
                owner = receipt.get("worker") or row.get("assignee")
                title = " ".join(row["title"].split())
                details = f" · {owner}" if owner else ""
                path = f" {receipt['worktree']}" if "worktree" in receipt else ""
                print(f"  {row['id']} P{row.get('priority', 2)} {title}{details}{path}")
        for task, receipt in active.items():
            if receipt["state"] in {"committing", "preparing"}:
                print(f"Recovery needed for {task} ({receipt['state']}) at {receipt['worktree']}.")
    validation = optional(root / ".studio/flow/impact.json")
    if validation.get("validation"):
        outcome = "passed" if validation["passed"] else "failed"
        print(f"Last validation: {outcome} {validation['baseline']} ({len(validation['validation'])} checks)")
    integration = optional(main / ".studio/flow/integration.json")
    if integration:
        print(f"Integration: integrated {integration['integration']} {integration['task']}")


def graph_table(title, headings, rows, note=""):
    def cell(tag, value):
        return f"<{tag}>{html.escape(str(value))}</{tag}>"
    header = "".join(cell("th", value) for value in headings)
    body = "".join("<tr>" + "".join(cell("td", value) for value in row) + "</tr>" for row in rows)
    return (f"<h1>{html.escape(title)}</h1><p>{html.escape(note)}</p>"
            f"<table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table>")


def graph_page(title, *tables):
    return ("<!doctype html><html lang='en'><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<style>body{background:#101521;color:#e4ebff;font:15px system-ui;padding:1rem}"
            "table{border-collapse:collapse;width:100%;text-align:left}td,th{padding:.5rem;"
            "border-bottom:1px solid #566277}th{font-weight:650}p{color:#b9c8e0}</style>"
            f"<title>{html.escape(title)}</title><body>" + "".join(tables) + "</body></html>")


def graph(root):
    main = beads.primary(root)
    snapshot = impact.system_graph(root)
    files = output(root)
    system_rows = [(edge["source"], edge["target"], edge["reason"], edge["kind"])
                   for edge in snapshot["edges"]]
    owners = [(node["id"], ", ".join(node["paths"]), ", ".join(node["checks"]))
              for node in snapshot["nodes"]]
    header = "System graph from Nx and declared gameplay relationships."
    if snapshot["warnings"]:
        header += " " + " ".join(snapshot["warnings"])
    system_page = graph_page(
        "System relationships",
        graph_table("System relationships", ("Source", "Consumer", "Relationship", "Origin"),
                    system_rows, header),
        graph_table("System ownership and validation", ("System", "Owns", "Checks"), owners,
                    "No project systems registered." if not owners else ""),
    )
    (files / "dependencies.html").write_text(system_page, encoding="utf8")
    tasks, _, note = queue(main)
    task_rows = [(row["id"], row["title"], row["status"], row.get("assignee") or "") for row in tasks]
    edges = []
    if tasks:
        template = "{{.IssueID}}\t{{.DependsOnID}}\t{{.Type}}"
        data = beads.call(main, "list", "--all", "--format", template, raw=True, readonly=True)
        edges = [line.split("\t") for line in data.splitlines() if line.count("\t") == 2]
    task_page = graph_page(
        "Task dependencies",
        graph_table("Task dependencies", ("Task", "Depends on", "Relationship"), edges,
                    note or ("No task dependencies recorded." if not edges else "")),
        graph_table("Beads task records", ("Task", "Title", "Status", "Assignee"), task_rows,
                    "No tasks in this project." if not task_rows and not note else ""),
    )
    (files / "beads-tasks.html").write_text(task_page, encoding="utf8")
    print(f"Nx: {len(owners)} projects, {len(system_rows)} dependencies")
    print(f"Beads: {len(tasks)} tasks, {len(edges)} dependencies")


def main(root):
    parser = argparse.ArgumentParser(description="Coordinate delegated studio work with Beads and Nx.")
    commands = parser.add_subparsers(dest="command", required=True)
    provision = commands.add_parser("setup")
    provision.add_argument("--no-install", action="store_true")
    for verb in ("status", "graph", "smoke"):
        commands.add_parser(verb)
    for verb in ("impact", "validate"):
        commands.add_parser(verb).add_argument("baseline", nargs="?", default="HEAD")
    direct = commands.add_parser("assign")
    direct.add_argument("task")
    direct.add_argument("--worker", required=True)
    direct.add_argument("--scope", action="append", required=True)
    commands.add_parser("submit")
    for verb in ("integrate", "release"):
        commands.add_parser(verb).add_argument("task")
    native = commands.add_parser("bd", help="Run native Beads in this project's shared database")
    native.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    try:
        if args.command == "setup":
            setup(root, not args.no_install)
        elif args.command == "smoke":
            load(root)
            for name in ("tools/flow.py", "workflow/systems.json", ".codex/hooks.json"):
                if not (root / name).is_file():
                    raise ConfigError(f"Missing installed workflow file: {name}")
            print("Workflow configuration is readable.")
        elif args.command == "bd":
            if not args.args or args.args[0] not in {"list", "ready", "show", "create", "label", "dep", "export", "backup"}:
                raise ConfigError("Use list, ready, show, create, label, dep, export or backup.")
            main = beads.primary(root)
            if args.args[0] in {"create", "label", "dep", "export", "backup"}:
                coordination.director_main(root)
            with coordination.reservations(main):
                print(beads.call(main, *args.args, raw=True), end="")
        elif args.command == "status":
            status(root)
        elif args.command == "graph":
            graph(root)
        else:
            if args.command in {"impact", "validate"}:
                handler = impact.analyze if args.command == "impact" else impact.validate
                args_for_handler = [root, args.baseline]
                if args.command == "validate":
                    from .cli import tools

                    args_for_handler.append(tools(root))
                result = store(root, handler(*args_for_handler))
            elif args.command == "assign":
                result = coordination.assign(root, args.task, args.worker, args.scope)
            elif args.command == "submit":
                result = coordination.submit(root)
            elif args.command == "integrate":
                result = coordination.integrate(root, args.task)
            else:
                result = coordination.release(root, args.task)
            print(json.dumps(result, indent=2, ensure_ascii=True))
            return 0 if result.get("passed", True) else 1
    except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as error:
        detail = getattr(error, "stderr", "") or str(error)
        print(f"Flow: {detail.strip()}", file=sys.stderr)
        return 2
    return 0
