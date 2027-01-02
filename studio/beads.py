"""Pinned local Beads provisioning and project-private task database access."""

from __future__ import annotations

import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
import tarfile
import urllib.request
import zipfile
from pathlib import Path

from .runner import ConfigError

VERSION = "1.5.1"
RELEASE = f"https://github.com/gastownhall/beads/releases/download/v{VERSION}"


def git(root, *args):
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True,
        text=True, encoding="utf8", errors="replace",
    ).stdout.strip()


def primary(root):
    first = git(root, "worktree", "list", "--porcelain").splitlines()[0]
    return Path(first.removeprefix("worktree ")).resolve()


def binary(root):
    name = "bd.exe" if os.name == "nt" else "bd"
    installed = root / ".studio" / "bin" / name
    return str(installed) if installed.is_file() else shutil.which(name)


def download(url):
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def provision(root):
    if found := binary(root):
        return found
    arch = {"amd64": "amd64", "x86_64": "amd64", "arm64": "arm64", "aarch64": "arm64"}
    system = platform.system().lower()
    machine = arch.get(platform.machine().lower())
    if system not in {"windows", "darwin", "linux"} or machine is None:
        raise ConfigError("Install the official Beads executable on PATH for this platform.")
    extension = "zip" if system == "windows" else "tar.gz"
    asset = f"beads_{VERSION}_{system}_{machine}.{extension}"
    checksum_rows = download(f"{RELEASE}/checksums.txt").decode().splitlines()
    expected = next((row.split()[0] for row in checksum_rows
                     if row.split() and row.split()[-1].lstrip("*") == asset), None)
    archive = download(f"{RELEASE}/{asset}")
    if expected != hashlib.sha256(archive).hexdigest():
        raise ConfigError("Beads release checksum did not match.")
    dest = root / ".studio" / "bin" / ("bd.exe" if system == "windows" else "bd")
    if system == "windows":
        with zipfile.ZipFile(io.BytesIO(archive)) as contents:
            name = next(n for n in contents.namelist() if Path(n).name == dest.name)
            payload = contents.read(name)
    else:
        with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as contents:
            member = next(m for m in contents.getmembers()
                          if m.isfile() and Path(m.name).name == dest.name)
            stream = contents.extractfile(member)
            payload = stream.read()
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = dest.with_suffix(".download")
    temp.write_bytes(payload)
    temp.chmod(0o755)
    temp.replace(dest)
    return str(dest)


def call(root, *args, readonly=False, raw=False, actor=None):
    executable = binary(root)
    if not executable:
        raise ConfigError("Beads is missing. Run python tools/flow.py setup.")
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("BEADS_", "BD_", "GIT_DIR", "GIT_WORK_TREE",
                                        "GIT_COMMON_DIR", "GIT_INDEX_FILE"))}
    env.update(BEADS_DIR=str(root / ".beads"), BD_NO_TELEMETRY="1", NO_COLOR="1")
    command = [executable, "--sandbox"]
    if actor:
        command.extend(["--actor", actor])
    if readonly:
        command.append("--readonly")
    if not raw:
        command.append("--json")
    result = subprocess.run(
        [*command, *args], env=env, cwd=root, input="", capture_output=True,
        text=True, encoding="utf8", errors="replace", timeout=90,
    )
    if result.returncode:
        raise ConfigError((result.stderr or result.stdout).strip()[-1600:])
    try:
        return result.stdout if raw else json.loads(result.stdout or "null")
    except ValueError as error:
        raise ConfigError(f"Beads returned invalid JSON for {args[0]}.") from error


def init(root):
    # An existing workspace is owned by the game. Leave its storage mode and history intact.
    if (root / ".beads/metadata.json").is_file():
        return
    call(root, "init", "--prefix", "game", "--non-interactive", "--no-adopt",
         "--skip-agents", "--skip-hooks", "--stealth", "--init-if-missing", raw=True)


def rows(root, command):
    value = call(root, command, "--limit", "0", readonly=True)
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(row, dict) or "id" not in row for row in value):
        raise ConfigError(f"Unexpected Beads {command} result.")
    return value
