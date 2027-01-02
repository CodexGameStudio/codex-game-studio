"""Director dispatch, submission, and integration against a shared Beads queue."""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import subprocess
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from uuid import uuid4

from . import beads, impact
from .director import require_director
from .runner import ConfigError, load, require_production, write_json

git = beads.git


@contextmanager
def reservations(main):
    directory = Path(git(main, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    directory = directory / "studio"
    directory.mkdir(exist_ok=True)
    # Beads owns issue state. This lock serializes participating writes in embedded mode.
    with sqlite3.connect(directory / "coordination.sqlite", timeout=90) as lock:
        lock.execute("CREATE TABLE IF NOT EXISTS mutex (id INTEGER)")
        lock.execute("BEGIN IMMEDIATE")
        manifest = directory / "reservations.json"
        yield manifest, json.loads(manifest.read_text(encoding="utf8")) if manifest.exists() else {}


def issue(main, task):
    result = beads.call(main, "show", "--", task, readonly=True)
    if isinstance(result, list) and len(result) == 1:
        return result[0]
    raise ConfigError(f"Beads could not resolve {task}.")


def covers(scope, path):
    if os.name == "nt":
        scope, path = scope.casefold(), path.casefold()
    return path == scope or path.startswith(scope + "/")


def scope_paths(main, paths):
    scopes = sorted({PurePosixPath(p.replace("\\", "/")).as_posix().rstrip("/") for p in paths})
    for scope in scopes:
        path = PurePosixPath(scope)
        if (path.is_absolute() or ".." in path.parts or ":" in scope
                or tuple(part.casefold() for part in path.parts[:1]) in {(".git",), (".studio",), (".beads",)}
                or not (main / scope).resolve().is_relative_to(main)
                or scope in {"", "."}):
            raise ConfigError(f"Use a project-relative, non-root scope: {scope}")
    return scopes


def director_main(root):
    require_director(root)
    main = beads.primary(root)
    if root != main:
        raise ConfigError("Run Director coordination in the primary game checkout.")
    return main


def assign(root, task, worker, paths):
    main = director_main(root)
    require_production(load(main))
    if load(main).get("workspace") != "project":
        raise ConfigError("Assign work in an initialized game checkout.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", task):
        raise ConfigError("Invalid Beads task ID.")
    scopes = scope_paths(main, paths)
    with reservations(main) as (manifest, active):
        ticket = issue(main, task)
        if task in active:
            raise ConfigError(f"{task} already has a reservation. Inspect flow status.")
        if ("approved" not in (ticket.get("labels") or []) or ticket.get("status") != "open"
                or ticket.get("assignee") or task not in {row["id"] for row in beads.rows(main, "ready")}):
            raise ConfigError(f"{task} must be unassigned, ready and labeled approved.")
        for other, reservation in active.items():
            for path in reservation["scope"]:
                if any(covers(path, wanted) or covers(wanted, path) for wanted in scopes):
                    raise ConfigError(f"{task} overlaps {other} at {path}.")
        baseline = git(main, "rev-parse", "HEAD")
        suffix = f"{task}-{uuid4().hex[:8]}"
        worktree = main.parent / f"{main.name}-work-{suffix}"
        branch = f"studio/{suffix}"
        receipt = dict(task=task, worker=worker, scope=scopes, baseline=baseline,
                       worktree=str(worktree), branch=branch, state="preparing")
        active[task] = receipt
        write_json(manifest, active)
        # Record intent first so an interruption is visible and recoverable.
        git(main, "worktree", "add", "-b", branch, str(worktree), baseline)
        if (main / "node_modules/nx/package.json").is_file():
            npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
            if not npm:
                raise ConfigError("npm must be available to install locked tools in the worktree.")
            subprocess.run([npm, "ci", "--prefer-offline", "--no-audit", "--no-fund"],
                           cwd=worktree, check=True, capture_output=True, text=True)
        beads.call(main, "update", "--claim", "--", task, actor=worker)
        receipt["state"] = "assigned"
        write_json(manifest, active)
        return receipt


def allowed_changes(analysis, receipt):
    changed = {row[key] for row in analysis["changes"]
               for key in ("path", "previous") if row.get(key)}
    if not changed:
        raise ConfigError("No changed files to submit.")
    outside = sorted(path for path in changed
                     if not any(covers(scope, path) for scope in receipt["scope"]))
    if outside:
        raise ConfigError("Changes outside the assigned scope: " + ", ".join(outside))
    for path in sorted(changed):
        yield path


def submit(root):
    main = beads.primary(root)
    # Validate outside the shared write lock so other workers can finish independently.
    with reservations(main) as (_, active):
        receipt = next((ticket for ticket in active.values()
                        if Path(ticket["worktree"]).resolve() == root), None)
        if not receipt:
            raise ConfigError("This worktree has no active assignment.")
        if receipt["state"] == "submitted":
            return receipt
        if receipt["state"] != "assigned":
            raise ConfigError("The Director must recover the interrupted assignment.")
    baseline, task = receipt["baseline"], receipt["task"]
    head = git(root, "rev-parse", "HEAD")
    if head != baseline or git(root, "branch", "--show-current") != receipt["branch"]:
        raise ConfigError("The assignment needs recovery. Commit through flow submit.")
    analysis = impact.analyze(root, baseline)
    changed = list(allowed_changes(analysis, receipt))
    git(root, "--literal-pathspecs", "add", "-A", "--", *changed)
    tree = git(root, "write-tree")
    from .cli import tools

    result = impact.validate(root, baseline, tools(root))
    local = root / ".studio/flow"
    local.mkdir(parents=True, exist_ok=True)
    write_json(local / "impact.json", result)
    if not result["passed"] or not result["checks"]:
        raise ConfigError("Submission needs passing configured checks. See .studio/flow/impact.json.")
    with reservations(main) as (manifest, active):
        if active.get(task) != receipt:
            raise ConfigError("The assignment changed during validation.")
        ticket = issue(main, task)
        if ticket.get("status") != "in_progress" or ticket.get("assignee") != receipt["worker"]:
            raise ConfigError("This assignment no longer owns the Beads task.")
        if sorted(allowed_changes(result, receipt)) != changed:
            raise ConfigError("The validated path set changed during submission.")
        if impact.fingerprint(root, baseline) != result["fingerprint"]:
            raise ConfigError("File contents changed after validation. Submit again.")
        if (git(root, "write-tree") != tree or git(root, "diff", "--name-only")
                or git(root, "ls-files", "--others", "--exclude-standard")):
            raise ConfigError("Files changed while staging. Submit again.")
        # The tree and expected commit message allow recovery if Git has committed but the
        # reservation update is interrupted.
        receipt.update(state="committing", tree=tree)
        active[task] = receipt
        write_json(manifest, active)
        git(root, "commit", "-m", f"Implement {task}")
        commit = git(root, "rev-parse", "HEAD")
        if git(root, "rev-parse", f"{commit}^{{tree}}") != tree:
            raise ConfigError("The committed tree differs from the validated staged tree.")
        receipt.update(state="submitted", commit=commit)
        write_json(manifest, active)
        return receipt


def integrate(root, task):
    main = director_main(root)
    with reservations(main) as (manifest, active):
        receipt = active.get(task, {})
        if receipt.get("state") == "committing":
            worktree = Path(receipt["worktree"])
            if (git(worktree, "rev-parse", "HEAD^") == receipt["baseline"]
                    and git(worktree, "rev-parse", "HEAD^{tree}") == receipt["tree"]
                    and git(worktree, "log", "-1", "--format=%s") == f"Implement {task}"):
                receipt.update(state="submitted", commit=git(worktree, "rev-parse", "HEAD"))
                write_json(manifest, active)
        if receipt.get("state") != "submitted":
            raise ConfigError("A validated submission is required before integration.")
        before = git(main, "rev-parse", "HEAD")
        commit = receipt["commit"]
        already = subprocess.run(["git", "merge-base", "--is-ancestor", commit, before],
                                 cwd=main).returncode == 0
        if not already:
            ticket = issue(main, task)
            if ticket.get("status") != "in_progress" or ticket.get("assignee") != receipt["worker"]:
                raise ConfigError("The submitted worker no longer owns the task.")
            if git(main, "status", "--porcelain"):
                raise ConfigError("Keep the integration checkout clean. Unrelated edits are present.")
            try:
                git(main, "merge", "--no-commit", "--no-ff", commit)
                from .cli import tools

                result = impact.validate(main, before, tools(main))
                local = main / ".studio/flow"
                local.mkdir(parents=True, exist_ok=True)
                write_json(local / "impact.json", result)
                if not result["passed"] or not result["checks"]:
                    raise ConfigError("Combined changes failed validation. See .studio/flow/impact.json.")
                if impact.fingerprint(main, before) != result["fingerprint"]:
                    raise ConfigError("Combined changes moved after validation.")
                if git(main, "diff", "--name-only") or git(main, "ls-files", "--others", "--exclude-standard"):
                    raise ConfigError("Integration checks left unstaged changes. Review output.")
                git(main, "commit", "-m", f"Integrate {task}")
            except (Exception, KeyboardInterrupt):
                if subprocess.run(["git", "rev-parse", "--verify", "MERGE_HEAD"], cwd=main,
                                  capture_output=True).returncode == 0:
                    git(main, "merge", "--abort")
                raise
        integrated = git(main, "rev-parse", "HEAD")
        if issue(main, task).get("status") != "closed":
            beads.call(main, "close", "--reason", f"Integrated and validated at {integrated}",
                       "--", task, actor=receipt["worker"])
        receipt.update(state="integrated", integration=integrated)
        (main / ".studio/flow").mkdir(parents=True, exist_ok=True)
        write_json(main / ".studio/flow/integration.json", receipt)
        del active[task]
        write_json(manifest, active)
        return receipt


def release(root, task):
    main = director_main(root)
    with reservations(main) as (manifest, active):
        receipt = active.get(task)
        if not receipt:
            raise ConfigError("No active reservation for this task.")
        ticket = issue(main, task)
        if ticket.get("status") == "in_progress" and ticket.get("assignee") == receipt["worker"]:
            beads.call(main, "update", "--status", "open", "--assignee=", "--if-status", "in_progress",
                       "--if-assignee", receipt["worker"], "--", task, actor=receipt["worker"])
        del active[task]
        write_json(manifest, active)
        return receipt
