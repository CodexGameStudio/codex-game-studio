"""Project-local setup. Never touch a user's home config or overwrite another project's scripts."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from . import roadmap
from .profiles import ENGINES, discover_tools, make_profile
from .runner import ConfigError, load, require_production, validate, write_json

MCP_NAMES = ("game_studio", "studio_assets", "unity_editor", "unreal_editor", "playwright")
REQUIRED = (
    "AGENTS.md",
    "studio.py",
    "studio.json",
    ".codex/config.toml",
    "studio/cli.py",
    "studio/desk.py",
    "studio/beads.py",
    "studio/coordination.py",
    "studio/director.py",
    "studio/flow.py",
    "studio/impact.py",
    "tools/flow.py",
    "package.json",
    "package-lock.json",
    "nx.json",
    "workflow/project.json",
    "workflow/systems.json",
    "workflow/capabilities.json",
    ".codex/hooks.json",
    "docs/Director.md",
    "docs/Impact.md",
    "studio/runner.py",
    "studio/roadmap.py",
    "studio/profiles.py",
    "studio/setup.py",
    "studio/mcp_server.py",
    "studio/asset_mcp.py",
    "studio/blender_live.py",
    "studio/__init__.py",
    "docs/Engines.md",
    "docs/Runner.md",
    "docs/MCP-server.md",
    "docs/Assets.md",
    "docs/Settings.md",
    "docs/Studio.md",
    "docs/MCP.md",
    "docs/Project.md",
    "docs/Playtests.md",
    "Verify.cmd",
)
DEMO = (
    "example/index.html",
    "example/logic.js",
    "example/logic-test.mjs",
    "example/game.js",
    "example/test.mjs",
)


def mcp_info(text):
    return tomllib.loads(text).get("mcp_servers", {})


def enable(text, name, value, port=None):
    if name not in MCP_NAMES or name not in mcp_info(text):
        raise ConfigError("Unknown studio server. Use python studio.py mcp list.")
    if port is not None and (name != "unreal_editor" or not 1 <= port <= 65535):
        raise ConfigError("Only unreal_editor accepts a --port, from 1 through 65535.")
    lines = text.splitlines(keepends=True)
    active = False
    found = set()
    for i, line in enumerate(lines):
        if line.lstrip().startswith("["):
            active = line.strip() == "[mcp_servers." + name + "]"
        elif active:
            for key, replacement in (
                ("enabled", "true" if value else "false"),
                ("url", f'"http://127.0.0.1:{port}/mcp"'),
            ):
                if key == "url" and port is None:
                    continue
                if re.match(rf"^\s*{key}\s*=", line):
                    lines[i] = f"{key} = {replacement}\n"
                    found.add(key)
    if "enabled" not in found or (port is not None and "url" not in found):
        raise ConfigError(
            "Expected a standard studio MCP table. Edit the server directly in .codex/config.toml."
        )
    updated = "".join(lines)
    if mcp_info(updated)[name].get("enabled") != value:
        raise ConfigError("Server update failed validation.")
    return updated


def change_server(root, name, value, port=None):
    require_production(load(root))
    path = root / ".codex/config.toml"
    if not path.resolve().is_relative_to(root):
        raise ConfigError("Refusing to update configuration outside this project.")
    original = path.read_text(encoding="utf-8-sig")
    updated = enable(original, name, value, port)
    if updated != original:
        temp = path.with_suffix(".toml.studio-tmp")
        with temp.open("x", encoding="utf8", newline="\n") as f:
            f.write(updated)
        os.replace(temp, path)


def generated(engine, project):
    profile = make_profile(engine, project)
    profile["pipelines"] = {
        "verify": [key for key in ("check", "playtest") if key in profile["commands"]]
    }
    return validate(profile)


def template_files(root, demo=False):
    files = list(REQUIRED)
    files.append("studio/LICENSE")
    for pattern in (
        ".codex/agents/*.toml",
        ".agents/skills/*/SKILL.md",
        ".agents/skills/*/agents/openai.yaml",
    ):
        files.extend(path.relative_to(root).as_posix() for path in sorted(root.glob(pattern)))
    if demo:
        files.extend(DEMO)
    return files


def empty_game(dest):
    """An empty checkout, notes or placeholder files have no engine to adopt."""
    if not dest.exists():
        return True
    for path in dest.iterdir():
        if path.name in {
            ".git",
            ".gitignore",
            ".gitattributes",
            ".gitkeep",
            "desktop.ini",
            ".DS_Store",
        }:
            continue
        if path.is_file() and (
            path.suffix.lower() in {".txt", ".md", ".rtf"}
            or (
                path.stat().st_size == 0
                and path.suffix.lower() not in {".godot", ".uproject", ".blend"}
            )
        ):
            continue
        return False
    return True


def project_instructions(source):
    _, heading, body = source.read_bytes().partition(b"## Studio workflow")
    if not heading:
        raise ConfigError("Missing shared workflow in template AGENTS.md.")
    return (
        b"# Game studio\n\nThis folder is the initialized game project. Work here. "
        b"Never run init or new from here or create a sibling game. "
        b"Missing game files are normal before production.\n\n" + heading + body
    )


def init_project(root, dest, engine, merge=False, with_git=True, new_game=False):
    if load(root).get("workspace") != "template":
        raise ConfigError("Already initialized. Stay in this game folder. Use $new-game for planning.")
    dest = dest.resolve()
    if (
        dest == root
        or root.is_relative_to(dest)
        or dest.is_relative_to(root)
        or dest == Path(dest.anchor)
    ):
        raise ConfigError(
            "Choose a separate game folder outside the template, not a parent or drive root."
        )
    if with_git and not (dest / ".git").exists() and any((p / ".git").exists() for p in dest.parents):
        raise ConfigError("Choose a project root outside the enclosing Git repository.")
    if dest.exists() and not dest.is_dir():
        raise ConfigError("The destination must be a directory.")
    if engine not in (*ENGINES, "auto", "demo"):
        raise ConfigError("Unknown engine profile. See studio.py init --help.")
    demo = engine == "demo"
    if demo and new_game:
        raise ConfigError("Choose either a demo copy or a new game.")
    planning = not demo and (new_game or empty_game(dest))
    if planning:
        if any((dest / name).exists() or (dest / name).is_symlink()
               for name in ("docs/Plan.md", "docs/Game_Master_Plan.md")):
            raise ConfigError("Keep the existing game plan safe. Choose a fresh game folder.")
        config = {
            "name": dest.name,
            "phase": "questionnaire",
            "roadmap_version": roadmap.VERSION,
            "engine": "undecided",
            "commands": {},
            "pipelines": {},
        }
        if engine != "auto":
            config["candidate"] = engine
    else:
        config = load(root) if demo else generated(engine, dest)
        config["phase"] = "production"
    config["workspace"] = "project"
    if demo and not all((root / p).is_file() for p in DEMO):
        raise ConfigError("Use --engine demo only from the original template.")
    files = template_files(root, demo)
    if planning:
        files.append("START HERE.md")
    writes = {}
    blocked = []
    for rel in files:
        path = dest / rel
        source = root / rel
        if not source.is_file() or not source.resolve().is_relative_to(root):
            raise ConfigError(f"Missing template file: {rel}. Run init from the template.")
        if (
            not path.resolve().is_relative_to(dest)
            or path.is_symlink()
            or any(p.exists() and not p.is_dir() for p in path.parents)
        ):
            raise ConfigError(f"Destination path conflict: {rel}")
        content = project_instructions(source) if rel == "AGENTS.md" else source.read_bytes()
        if path.exists():
            if rel == "AGENTS.md" and merge and path.is_file() and path.stat().st_nlink == 1:
                writes[rel] = path.read_bytes() + b"\n\n" + content
            else:
                blocked.append(rel)
        else:
            writes[rel] = content
    if blocked:
        raise ConfigError(
            "No files written. Existing files: "
            + ", ".join(blocked)
            + ". Use --merge-instructions to append only to AGENTS.md. See docs/Studio.md for custom installs."
        )
    cfg = writes[".codex/config.toml"].decode("utf-8-sig")
    for name in MCP_NAMES:
        cfg = enable(
            cfg,
            name,
            name == "game_studio"
            or name == "studio_assets"
            and config["engine"] in {"blender", "godot"},
        )
    if os.name != "nt":
        cfg = cfg.replace('command = "python"', 'command = "python3"').replace('"msedge"', '"chrome"')
    writes[".codex/config.toml"] = cfg.encode("utf8")
    writes["studio.json"] = (json.dumps(config, indent=2, ensure_ascii=False) + "\n").encode("utf8")
    if (planning or config["engine"] == "godot") and "STUDIO_GODOT" not in discover_tools(dest):
        godot = discover_tools(root).get("STUDIO_GODOT")
        local = dest / ".studio/local.json"
        if godot and not local.exists() and local.resolve().is_relative_to(dest):
            writes[".studio/local.json"] = (
                json.dumps({"STUDIO_GODOT": godot}, indent=2) + "\n"
            ).encode("utf8")
    # Keep existing ignore rules and add only the studio's generated output.
    ignore = dest / ".gitignore"
    if ignore.exists() and (not ignore.is_file() or ignore.is_symlink() or ignore.stat().st_nlink != 1):
        raise ConfigError("Check the destination .gitignore file.")
    saved = ignore.read_bytes() if ignore.exists() else b""
    ignores = (b".studio/", b".nx/", b"node_modules/", b".beads/", b"__pycache__/")
    needed = [rule for rule in ignores if rule not in saved.splitlines()]
    if needed:
        writes[".gitignore"] = saved + b"\n# Local game studio state\n" + b"\n".join(needed) + b"\n"
    # Preflight finishes before creating any project files.
    dest.mkdir(parents=True, exist_ok=True)
    for rel, data in writes.items():
        p = dest / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        mode = "wb" if rel == ".gitignore" or (merge and rel == "AGENTS.md") else "xb"
        with p.open(mode) as stream:
            stream.write(data)
    if (
        with_git
        and shutil.which("git")
        and not any((p / ".git").exists() for p in (dest, *dest.parents))
    ):
        hidden = (
            subprocess.CREATE_NO_WINDOW
            if os.name == "nt" and Path(sys.executable).stem.lower() == "pythonw"
            else 0
        )
        subprocess.run(
            ["git", "init", "--quiet", "-b", "main"],
            cwd=dest, check=True, creationflags=hidden,
        )
    install_manifest = dest / ".studio/installed.json"
    install_manifest.parent.mkdir(exist_ok=True)
    if not install_manifest.resolve().is_relative_to(dest) or install_manifest.exists():
        raise ConfigError("Check the destination's local studio state.")
    write_json(install_manifest, [name for name in writes if not name.startswith(".studio/")])
    return config


def _replace_profile(root, new):
    current = root / "studio.json"
    if current.exists():
        backup = root / ".studio" / "backups"
        if not backup.resolve().is_relative_to(root) or current.is_symlink():
            raise ConfigError("Refusing to write through a linked project path.")
        backup.mkdir(exist_ok=True, parents=True)
        import time

        old = backup / f"studio-{time.time_ns()}.json"
        shutil.copyfile(current, old)
        print("Previous profile saved to", old)
    write_json(current, new)
    return new


def configure(root, engine):
    current = load(root)
    require_production(current)
    if current.get("workspace") == "template":
        raise ConfigError("Keep the template intact. Configure the game in its own folder.")
    new = generated(engine, root)
    if "revision" in current:
        if new["engine"] != current["engine"]:
            raise ConfigError("This changes the approved engine. Review a revised plan first.")
        new["revision"] = current["revision"]
    if "roadmap_version" in current:
        new["roadmap_version"] = current["roadmap_version"]
    new.update(workspace="project", phase="production")
    return _replace_profile(root, new)


def _plan_revision(root, engine, config=None):
    plan = roadmap.plan_text(root)
    if not plan or engine not in ENGINES:
        raise ConfigError("A nonempty plan and an explicit engine profile are required.")
    if config is None:
        config = load(root)
    if "roadmap_version" in config:
        roadmap.validate_plan(plan, config["roadmap_version"])
    # Bind the review to the proposal, target folder and engine, independent of line endings.
    payload = json.dumps([str(root), engine, plan]).encode("utf8")
    return hashlib.sha256(payload).hexdigest()[:12]


def review(root, engine):
    config = load(root)
    if config.get("phase") not in {"questionnaire", "review"} and not config.get("revision"):
        raise ConfigError("Only games using the new-game workflow can submit a plan.")
    revision = _plan_revision(root, engine, config)
    config.update(phase="review", candidate=engine, revision=revision)
    write_json(root / "studio.json", config)
    return revision


def approve(root, revision):
    config = load(root)
    if config.get("phase") != "review" or config.get("revision") != revision:
        raise ConfigError("Present the current plan and obtain explicit approval for that revision.")
    engine = config.get("candidate")
    if _plan_revision(root, engine, config) != revision:
        raise ConfigError("The plan changed. Run review again and request fresh approval.")
    if engine == config["engine"]:
        # A revised milestone or direction can keep existing custom test commands.
        new = dict(config)
        new.pop("candidate", None)
    else:
        new = generated(engine, root)
    if "roadmap_version" in config:
        new["roadmap_version"] = config["roadmap_version"]
    new.update(workspace="project", phase="production", revision=revision)
    return _replace_profile(root, new)
