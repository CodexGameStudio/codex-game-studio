"""Run a named, trusted project test. File paths in reports are relative to the run."""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

NAME = re.compile(r"[a-z][a-z0-9-]{0,47}\Z")
TOKEN = re.compile(r"\{(out|root|python|env:[A-Za-z_]\w*)\}")
FIELDS = {"argv", "requires", "timeout", "evidence", "verify", "fail_if_output"}


class ConfigError(ValueError):
    pass


def validate(config):
    if not isinstance(config, dict) or any(
        not isinstance(config.get(k), str) or not config[k].strip() for k in ("engine", "name")
    ):
        raise ConfigError("Give studio.json a name and engine.")
    commands = config.get("commands")
    pipelines = config.get("pipelines", {})
    if not isinstance(commands, dict) or not isinstance(pipelines, dict):
        raise ConfigError("commands and pipelines must be objects.")
    if set(commands) & set(pipelines) or any(not NAME.fullmatch(n) for n in [*commands, *pipelines]):
        raise ConfigError(
            "Use unique lower-case command and pipeline names with letters, digits or hyphens."
        )
    for name, spec in commands.items():
        if not isinstance(spec, dict) or set(spec) - FIELDS:
            raise ConfigError(f"{name} has unknown command fields. See docs/Runner.md.")
        for k in ["argv", "requires", "evidence", "fail_if_output"]:
            val = spec.get(k, [])
            if not isinstance(val, list) or any(
                not isinstance(t, str) or not t or "\0" in t for t in val
            ):
                raise ConfigError(f"{name}.{k} must be a list of nonempty strings.")
        timeout = spec.get("timeout", 180)
        if not spec.get("argv") or type(timeout) is not int or not 1 <= timeout <= 86400:
            raise ConfigError(f"Check {name}.argv and integer timeout (1..86400 seconds).")
        if spec.get("verify") not in (None, "unity-xml", "unreal-json"):
            raise ConfigError(f"Unsupported verification for {name}.")
        for pattern in spec.get("evidence", []):
            parts = pattern.replace("\\", "/").split("/")
            if (
                not Path(pattern).parts
                or any(part == ".." or ("**" in part and part != "**") for part in parts)
                or Path(pattern).drive
                or pattern.startswith(("/", "\\"))
            ):
                raise ConfigError(f"{name} evidence must stay under its output folder.")
    for name, parts in pipelines.items():
        if (
            not isinstance(parts, list)
            or not parts
            or any(not isinstance(p, str) or p not in commands for p in parts)
        ):
            raise ConfigError(f"{name} needs an ordered list of existing command names.")
        if len(parts) != len(set(parts)):
            raise ConfigError(f"Repeated command in {name}. Use distinct names for separate runs.")
    return config


def load(root):
    return validate(json.loads((root / "studio.json").read_text(encoding="utf-8-sig")))


def require_production(config):
    if config.get("phase", "production") != "production" or config["engine"] == "undecided":
        raise ConfigError(
            "Production is paused. Use $new-game in this folder and wait for explicit "
            "user approval of the current plan before starting work."
        )


def write_json(path, value):
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    os.replace(tmp, path)


def resolve(spec, root, out, tools):
    def expand(s):
        def sub(m):
            token = m[1]
            if token.startswith("env:"):
                name = token[4:]
                value = os.environ.get(name) or tools.get(name)
                if not value:
                    raise ConfigError(f"Set {name} or install the required tool.")
                return str(value)
            return {"root": str(root), "out": str(out), "python": sys.executable}[token]

        return TOKEN.sub(sub, s)

    argv = [expand(a) for a in spec["argv"]]
    for required in spec.get("requires", []):
        path = root / expand(required)
        if not path.exists():
            raise ConfigError(f"Missing {path}. See docs/Engines.md.")
    executable = argv[0]
    if "/" in executable or "\\" in executable:
        found = str(root / executable) if (root / executable).is_file() else None
    else:
        found = shutil.which(executable)
    if not found:
        raise ConfigError(f"Executable not found: {executable}")
    argv[0] = found
    return argv


def check_results(mode, out):
    if not mode:
        return
    if mode == "unity-xml":
        report = ET.parse(out / "results.xml").getroot()
        if (
            report.get("result", "").lower() not in {"passed", "success"}
            or int(report.get("passed", 0)) < 1
            or int(report.get("failed", 0)) != 0
            or int(report.get("inconclusive", 0)) > 0
        ):
            raise ValueError("Unity report did not confirm a passing test run.")
    elif mode == "unreal-json":
        report = json.loads((out / "Automation/index.json").read_text(encoding="utf-8-sig"))
        counts = ("failed", "succeeded", "succeededWithWarnings", "inProcess", "notRun")
        if not isinstance(report, dict) or any(
            type(report.get(k, 0)) is not int or report.get(k, 0) < 0 for k in counts
        ):
            raise ValueError("Invalid Unreal test counts.")
        if (
            report.get("failed") != 0
            or report.get("inProcess", 0)
            or report.get("notRun", 0)
            or report.get("succeeded", 0) + report.get("succeededWithWarnings", 0) < 1
        ):
            raise ValueError("Unreal report has failed, incomplete or zero successful tests.")


def invoke(argv, root, out, log, timeout):
    kwargs = (
        {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}
        if os.name == "nt"
        else {"start_new_session": True}
    )
    with log.open("wb") as stream:
        child = subprocess.Popen(
            argv,
            cwd=root,
            stdin=subprocess.DEVNULL,
            stdout=stream,
            stderr=subprocess.STDOUT,
            env={**os.environ, "STUDIO_OUT": str(out), "STUDIO_ROOT": str(root)},
            **kwargs,
        )
        try:
            return child.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            if child.poll() is None:
                if os.name == "nt":
                    subprocess.run(
                        ["taskkill.exe", "/PID", str(child.pid), "/T", "/F"],
                        check=False,
                        capture_output=True,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                        timeout=10,
                    )
                else:
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                if child.poll() is None:
                    child.kill()
                child.wait(timeout=10)
            raise


def run_step(root, work, name, spec, tools):
    start = time.monotonic()
    out = work / name
    out.mkdir()
    log = work / (name + ".log")
    log.touch()
    item = {
        "name": name,
        "exit_code": None,
        "status": "failed",
        "log": log.name,
        "reason": "",
        "evidence": [],
    }
    missing = []
    try:
        argv = resolve(spec, root, out, tools)
        status = invoke(argv, root, out, log, spec.get("timeout", 180))
        item["exit_code"] = status
        for pattern in spec.get("evidence", []):
            found = [
                p
                for p in out.glob(pattern)
                if p.is_file() and p.resolve().is_relative_to(out.resolve()) and p.stat().st_size > 0
            ]
            if not found:
                missing.append(pattern)
            item["evidence"].extend(p.relative_to(work).as_posix() for p in sorted(found)[:60])
        if status != 0:
            raise ValueError(f"Exit code {status}. Inspect {log.name}")
        if missing:
            raise ValueError("Missing or empty evidence: " + ", ".join(missing))
        if spec.get("fail_if_output"):
            with log.open(encoding="utf8", errors="replace") as stream:
                for line in stream:
                    if any(part.casefold() in line.casefold() for part in spec["fail_if_output"]):
                        raise ValueError(f"Error marker found. Inspect {log.name}")
        check_results(spec.get("verify"), out)
        item["status"] = "passed"
    except ConfigError as e:
        item.update(status="blocked", reason=str(e))
    except subprocess.TimeoutExpired:
        item["reason"] = "Timed out. Inspect " + log.name
    except (OSError, ValueError, TypeError, ET.ParseError) as e:
        item["reason"] = str(e)[:350]
    item["elapsed_sec"] = round(time.monotonic() - start, 3)
    return item


def run(root, config, target, tools, *, return_report=False):
    require_production(config)
    steps = config.get("pipelines", {}).get(target, [target])
    if not steps or any(s not in config["commands"] for s in steps):
        raise ConfigError(
            f"Unknown target {target!r}. Run python studio.py doctor for available checks."
        )
    start = time.monotonic()
    rid = dt.datetime.now(dt.UTC).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:8]
    work = root / ".studio" / "runs" / rid
    if not work.resolve().is_relative_to(root.resolve()):
        raise ConfigError("The output directory must be inside the project.")
    work.mkdir(parents=True)
    report = {
        "run_id": rid,
        "name": config["name"],
        "engine": config["engine"],
        "target": target,
        "status": "passed",
        "steps": [],
    }
    for name in steps:
        item = run_step(root, work, name, config["commands"][name], tools)
        report["steps"].append(item)
        print(
            f"{item['status'].upper():7} {name} ({item['elapsed_sec']:g}s) {item['reason']}", flush=True
        )
        if item["status"] != "passed":
            report["status"] = item["status"]
            break
    report["elapsed_sec"] = round(time.monotonic() - start, 3)
    write_json(work / "report.json", report)
    write_json(work.parent.parent / "latest.json", report)
    print(f"Report: {work / 'report.json'}")
    status = {"passed": 0, "failed": 1, "blocked": 2}[report["status"]]
    return (status, report) if return_report else status
