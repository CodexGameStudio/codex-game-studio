"""Map Git changes to real systems and their cascading checks."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from . import runner

SYSTEMS = "workflow/systems.json"
GLOBAL_INPUTS = {
    SYSTEMS, "studio.json", "nx.json", "package.json", "package-lock.json",
    "pnpm-lock.yaml", "yarn.lock", ".gitmodules", ".gitattributes", ".nxignore",
}


def git(root, *args):
    result = subprocess.run(
        ["git", *args], cwd=root, capture_output=True, check=False, timeout=60,
    )
    if result.returncode:
        raise runner.ConfigError(result.stderr.decode(errors="replace").strip())
    return result.stdout


def revision(root, baseline):
    return git(root, "rev-parse", "--verify", "--end-of-options",
               f"{baseline}^{{commit}}").decode("ascii").strip()


def diff_views(baseline):
    # Keep each layer even when a later edit cancels an earlier one.
    return {
        "committed": [baseline, "HEAD"],
        "staged": ["--cached", "HEAD"],
        "unstaged": [],
    }


def untracked(root):
    return git(root, "ls-files", "-z", "--others", "--exclude-standard").split(b"\0")[:-1]


def changed_paths(root, baseline):
    changes = []
    for layer, args in diff_views(baseline).items():
        raw = git(root, "diff", "--name-status", "-z", "--no-ext-diff",
                  "--find-renames", *args, "--").split(b"\0")[:-1]
        fields = iter(raw)
        for status in fields:
            path = os.fsdecode(next(fields))
            if status[:1] in (b"R", b"C"):
                previous, path = path, os.fsdecode(next(fields))
                changes.append({"layer": layer, "status": status.decode("ascii"),
                                "path": path, "previous": previous})
            else:
                changes.append({"layer": layer, "status": status.decode("ascii"), "path": path})
    changes.extend({"layer": "untracked", "status": "?", "path": os.fsdecode(path)}
                   for path in untracked(root))
    return changes


def fingerprint(root: Path, baseline: str) -> str:
    """Bind the baseline, index, working tree and nonignored untracked files."""
    baseline = revision(root, baseline)
    digest = hashlib.sha256(baseline.encode("ascii"))

    def add(value):
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)

    for layer, args in diff_views(baseline).items():
        add(layer.encode("ascii"))
        add(git(root, "diff", "--binary", "--no-ext-diff", "--no-textconv",
                "--full-index", "--submodule=short", *args, "--"))
    working_paths = git(root, "diff", "--name-only", "-z", "--no-ext-diff",
                        "--no-renames", "HEAD", "--").split(b"\0")[:-1]
    for raw_path in sorted(set(working_paths) | set(untracked(root))):
        path = root / os.fsdecode(raw_path)
        add(raw_path)
        if path.is_symlink():
            add(b"symlink")
            add(os.fsencode(os.readlink(path)))
        elif path.is_file():
            add(b"executable" if path.stat().st_mode & 0o111 else b"file")
            with path.open("rb") as stream:
                add(hashlib.file_digest(stream, "sha256").digest())
        elif not path.exists():
            add(b"missing")
        else:
            raise runner.ConfigError(f"Cannot fingerprint input {path}.")
    return digest.hexdigest()


def read_object(path):
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise runner.ConfigError(f"{path.name} must contain a JSON object.")
    return value


def nx_graph(root):
    if not (root / "nx.json").is_file():
        return {}, ""
    package = root / "node_modules" / "nx"
    node = shutil.which("node")
    try:
        bins = read_object(package / "package.json").get("bin", {})
        entry = bins.get("nx") if isinstance(bins, dict) else bins
        if not isinstance(entry, str) or not entry:
            raise ValueError("Missing published Nx executable")
        nx = (package / entry).resolve()
        if not nx.is_relative_to(package.resolve()) or not nx.is_file() or not node:
            raise ValueError("Node or Nx executable not found")
    except (OSError, ValueError):
        return {}, "Nx graph unavailable. Install the workspace's pinned dependencies."
    with tempfile.TemporaryDirectory(prefix="studio-nx-") as folder:
        output = Path(folder) / "graph.json"
        env = {**os.environ, "NX_DAEMON": "false"}
        try:
            result = subprocess.run(
                [node, str(nx), "graph", f"--file={output}"],
                cwd=root, env=env, capture_output=True, timeout=60, check=False,
            )
            if result.returncode:
                detail = (result.stderr or result.stdout).decode(errors="replace").strip()
                return {}, f"Nx graph failed. {detail[-300:]}"
            nx_data = read_object(output)
            graph = nx_data.get("graph", nx_data)
            if not isinstance(graph.get("nodes"), dict) or not isinstance(graph.get("dependencies"), dict):
                return {}, "Nx returned an unrecognized project graph."
            return graph, ""
        except (OSError, ValueError, AttributeError, subprocess.TimeoutExpired) as error:
            return {}, f"Nx graph unavailable. {error}"


def strings(value, label):
    if not isinstance(value, list) or any(not isinstance(item, str) or not item for item in value):
        raise runner.ConfigError(f"{label} must be a list of nonempty strings.")
    return value


def project_path(path):
    if "\\" in path or ":" in path or path.startswith("/") or ".." in path.split("/"):
        raise runner.ConfigError(f"Use a repository-relative path in {SYSTEMS}: {path!r}.")
    return path.rstrip("/") or "."


def system_graph(root: Path) -> dict:
    """Return a prerequisite-to-consumer graph merged with native Nx edges."""
    path = root / SYSTEMS
    manifest = read_object(path) if path.is_file() else {}
    systems = manifest.get("systems", {})
    if not isinstance(systems, dict):
        raise runner.ConfigError(f"{SYSTEMS} systems must be an object keyed by system ID.")
    inferred, warning = nx_graph(root)
    nodes = {
        name: {"id": name, "paths": [project_path(node["data"]["root"])], "checks": []}
        for name, node in inferred.get("nodes", {}).items()
    }
    for name, spec in systems.items():
        if not name or not isinstance(spec, dict):
            raise runner.ConfigError(f"Invalid system entry in {SYSTEMS}: {name!r}.")
        paths = strings(spec.get("paths", []), f"{name}.paths")
        checks = strings(spec.get("checks", []), f"{name}.checks")
        inherited = nodes.get(name, {}).get("paths", [])
        nodes[name] = {
            "id": name, "paths": list(dict.fromkeys([*inherited, *map(project_path, paths)])),
            "checks": list(dict.fromkeys(checks)),
        }

    edges = {}
    for dependencies in inferred.get("dependencies", {}).values():
        for link in dependencies:
            source, target = link["target"], link["source"]
            if source in nodes and target in nodes:
                kind = link.get("type", "dependency")
                edges[source, target, "nx", kind] = {
                    "source": source, "target": target, "kind": "nx", "reason": kind,
                }
    declared = manifest.get("relationships", [])
    if not isinstance(declared, list):
        raise runner.ConfigError(f"{SYSTEMS} relationships must be a list.")
    for link in declared:
        if not isinstance(link, dict):
            raise runner.ConfigError(f"Invalid relationship in {SYSTEMS}: {link!r}.")
        source, target, reason = link.get("source"), link.get("target"), link.get("reason")
        if not all(isinstance(item, str) and item.strip() for item in (source, target, reason)):
            raise runner.ConfigError(f"Each relationship in {SYSTEMS} needs source, target and reason.")
        if source not in nodes or target not in nodes:
            if not warning:
                raise runner.ConfigError(f"Unknown relationship endpoint: {source} → {target}.")
            continue
        edges[source, target, "declared", reason] = {
            "source": source, "target": target, "kind": "declared", "reason": reason,
        }

    global_inputs = strings(manifest.get("globalInputs", []), "globalInputs")
    return {
        "nodes": [nodes[key] for key in sorted(nodes)],
        "edges": [edges[key] for key in sorted(edges)],
        "warnings": [warning] if warning else [],
        "globalInputs": sorted(GLOBAL_INPUTS | set(map(project_path, global_inputs))),
    }


def within(path, prefix):
    return prefix == "." or path == prefix or path.startswith(prefix + "/")


def analyze(root: Path, baseline: str) -> dict:
    """Resolve changed paths to owning systems, consumers, and named checks."""
    baseline = revision(root, baseline)
    changes = changed_paths(root, baseline)
    graph = system_graph(root)
    config = runner.load(root)
    commands = config["commands"]
    pipelines = config.get("pipelines", {})
    paths = sorted({row[field] for row in changes for field in ("path", "previous") if field in row})
    direct = set()
    unmapped = []
    for path in paths:
        owners = {node["id"] for node in graph["nodes"]
                  if any(within(path, prefix) for prefix in node["paths"])}
        direct.update(owners)
        if not owners:
            unmapped.append(path)
    affected = set(direct)
    consumers = {}
    for edge in graph["edges"]:
        consumers.setdefault(edge["source"], set()).add(edge["target"])
    pending = list(direct)
    while pending:
        new = consumers.get(pending.pop(), set()) - affected
        affected.update(new)
        pending.extend(new)

    global_changes = [path for path in paths
                      if any(within(path, prefix) for prefix in graph["globalInputs"])]
    uncovered = [node["id"] for node in graph["nodes"]
                 if node["id"] in affected and not node["checks"]]
    selected = set()
    for node in graph["nodes"]:
        for check in node["checks"]:
            if check not in commands and check not in pipelines:
                raise runner.ConfigError(f"{node['id']} maps to an unknown studio check: {check}.")
            if node["id"] in affected:
                selected.update(pipelines.get(check, [check]))

    broad = bool(paths and (unmapped or global_changes or graph["warnings"] or uncovered))
    if broad:
        selected.update(commands)
        affected.update(node["id"] for node in graph["nodes"])
    ordered = list(dict.fromkeys([*pipelines.get("verify", []), *commands]))
    return {
        **graph, "baseline": baseline, "changes": changes, "direct": sorted(direct),
        "affected": sorted(affected), "unmapped": unmapped, "globalChanges": global_changes,
        "uncovered": uncovered, "mode": "broad" if broad else "targeted",
        "checks": [check for check in ordered if check in selected],
    }


def validate(root: Path, baseline: str, tools=None) -> dict:
    """Run the affected checks with the existing runner and record tested inputs."""
    before = fingerprint(root, baseline)
    result = analyze(root, baseline)
    selected = result["checks"]
    validation = []
    if selected:
        config = runner.load(root)
        pipeline = "studio-impact"
        config = {**config, "pipelines": {**config.get("pipelines", {}), pipeline: selected}}
        _, report = runner.run(root, config, pipeline, tools or {}, return_report=True)
        reported = {item["name"]: item for item in report["steps"]}
        for check in selected:
            item = reported.get(check)
            status = {"passed": "fresh", "blocked": "missing", "failed": "failed"}.get(
                item["status"] if item else "", "skipped",
            )
            validation.append({
                "check": check, "status": status, "reason": (
                    item["reason"] if item else "An earlier check did not pass."
                ),
                "report": f".studio/runs/{report['run_id']}/report.json",
            })
    elif result["changes"]:
        validation.append({"check": None, "status": "missing",
                           "reason": "No studio commands cover the changed inputs."})
    after = fingerprint(root, result["baseline"])
    if before != after:
        validation.append({"check": None, "status": "failed",
                           "reason": "The tested inputs changed during validation. Run it again."})
    return {
        **result, "fingerprint": before, "validation": validation,
        "passed": all(item["status"] == "fresh" for item in validation),
    }
