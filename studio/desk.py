"""Local preferences, handoffs and single-owner task claims for the lead checkout."""

import json
import re
import sqlite3
import tomllib
from contextlib import closing

from .runner import ConfigError, load, require_production, write_json

OPTIONS = {
    "Interview": {
        "Guided": "Ask a few questions at a time and offer a handoff by question 10.",
        "Quick": "Ask at most three key questions, then propose all remaining decisions.",
        "Let AI cook": "I delegate the remaining design decisions. Go straight to a proposed plan.",
    },
    "Engine": {
        key: (
            "Recommend an engine for the full game."
            if key == "Help me choose"
            else f"My preferred engine is {key}."
        )
        for key in ("Help me choose", "Unity", "Godot", "Unreal Engine", "Web", "Other")
    },
    "Team": {
        "One chat": "Keep implementation in one chat without delegation.",
        "Specialists as needed": "Propose specialists only for independent work with a clear payoff.",
        "Departments": "Propose persistent departments, ownership and permissions for review.",
    },
    "First goal": {
        "Playable loop": "First prove one playable loop with a failure and retry.",
        "Visual prototype": "First prove the look in one controllable scene.",
        "Technical prototype": "First test the riskiest technical assumption with a measurable target.",
    },
    "Reports": {
        "Concise": "Summarize changes, test evidence, gaps and the next step briefly.",
        "Explain as we go": "Explain each milestone and test result in beginner-friendly language.",
    },
}
DEFAULTS = {key: next(iter(values)) for key, values in OPTIONS.items()}


def local(root, filename):
    path = root / ".studio" / filename
    if (
        path.resolve() != path
        or path.is_symlink()
        or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1))
    ):
        raise ConfigError("Check the project for linked or shared studio files.")
    return path


def preferences(root):
    path = local(root, "preferences.json")
    if not path.exists():
        return {}
    data = json.loads(path.read_text(encoding="utf8"))
    if (
        not isinstance(data, dict)
        or data.keys() != OPTIONS.keys()
        or any(not isinstance(v, str) or v not in OPTIONS[k] for k, v in data.items())
    ):
        raise ConfigError(
            "Unknown studio preferences. Keep a copy and check the launcher version."
        )
    return data


def save_preferences(root, choices):
    if load(root).get("workspace") != "project":
        raise ConfigError("Choose an initialized game project.")
    preferences(root)
    if choices.keys() != OPTIONS.keys() or any(
        v not in OPTIONS[k] for k, v in choices.items()
    ):
        raise ConfigError("Select one option for each setting.")
    path = local(root, "preferences.json")
    path.parent.mkdir(exist_ok=True)
    write_json(path, choices)


def prompt(choices, concept, phase):
    if phase == "review":
        return (
            "$new-game Resume my pending review. Preserve my plan and answers. "
            "Discuss any requested changes before revising. Wait for explicit approval. "
            + OPTIONS["Reports"][choices["Reports"]]
        )
    if phase == "production":
        return (
            "Read the current studio brief and approved milestone. Summarize the next "
            "unclaimed task and latest checks. Ask before changing approved scope or staffing. "
            + OPTIONS["Reports"][choices["Reports"]]
        )
    return (
        "$new-game\n"
        + " ".join(opts[choices[k]] for k, opts in OPTIONS.items())
        + " Preserve my existing answers. Separate my choices from recommendations. "
        "Wait for explicit plan approval before building.\n\n"
        + (concept.strip() or "Resume my interview or ask for my game idea.")
    )


def claims(root):
    path = local(root, "tasks.sqlite")
    if not path.exists():
        return []
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute("SELECT task, owner FROM active ORDER BY task").fetchall()


def task(root, action, key, owner):
    cfg = load(root)
    require_production(cfg)
    if cfg.get("workspace") != "project":
        raise ConfigError("Use the lead game project for task claims.")
    if not all(re.fullmatch(r"[a-z][a-z0-9-]{0,47}", v) for v in (key, owner)):
        raise ConfigError("Use short lowercase names such as camera-pan and gameplay.")
    path = local(root, "tasks.sqlite")
    path.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS active(task TEXT PRIMARY KEY, owner TEXT NOT NULL)"
        )
        if action == "claim":
            try:
                db.execute("INSERT INTO active VALUES (?,?)", (key, owner))
            except sqlite3.IntegrityError:
                raise ConfigError(
                    "Already claimed. Check the brief before assigning again."
                ) from None
        elif action == "release":
            if not db.execute(
                "DELETE FROM active WHERE task=? AND owner=?", (key, owner)
            ).rowcount:
                raise ConfigError(
                    "No matching claim. Check the task and owner in the brief."
                )
        else:
            raise ConfigError("Choose claim or release.")


def report_summary(root):
    path = local(root, "latest.json")
    if not path.exists():
        return ["No test report yet."]
    report = json.loads(path.read_text(encoding="utf8"))
    if not isinstance(report, dict) or not isinstance(report.get("steps"), list):
        raise ConfigError("Unrecognized test report. Run verification again.")
    steps = report["steps"]
    if not all(isinstance(s, dict) for s in steps):
        raise ConfigError("Unrecognized test steps.")
    rows = [
        f"Last run {report.get('run_id', '?')} | {report.get('target')} {report.get('status')}"
    ]
    for s in steps[:6]:
        reason = " ".join(str(s.get("reason", "")).split())[:150]
        rows.append(
            f"{s.get('name')} {s.get('status')} {s.get('elapsed_sec', '?')}s {reason}".strip()
        )
    if len(steps) > 6:
        rows.append(f"{len(steps) - 6} more steps in .studio/latest.json")
    passed = {s.get("name") for s in steps if s.get("status") == "passed"}
    if report.get("target") != "verify" or report.get("status") != "passed":
        rows.append("Latest run is not a passing full verification.")
    if "playtest" not in passed:
        rows.append("No passing playtest recorded in this run.")
    if not any(s.get("evidence") for s in steps):
        rows.append("No evidence files recorded.")
    else:
        rows.append("Evidence listed in .studio/latest.json")
    return rows


def project_overrides(root):
    """Show only project settings, never infer the active model from a file."""
    path = root / ".codex/config.toml"
    if not path.is_file() or path.resolve() != path:
        return []
    config = tomllib.loads(path.read_text(encoding="utf-8-sig"))
    agents = config.get("agents", {})
    keys = [
        (config, "model", "model"),
        (config, "model_reasoning_effort", "effort"),
        (agents, "default_subagent_model", "agent model"),
        (agents, "default_subagent_reasoning_effort", "agent effort"),
    ]
    return [
        f"{label}={group[key]}"
        for group, key, label in keys
        if isinstance(group, dict) and key in group
    ]


def brief(root):
    cfg = load(root)
    phase = cfg.get("phase", "production")
    engine = cfg.get("candidate", cfg["engine"])
    rows = [
        f"{cfg['name']} | {cfg.get('workspace', 'project')} | {phase} | {engine} | {cfg.get('revision', 'no revision')}"
    ]
    pins = project_overrides(root)
    if pins:
        rows.append("Project overrides: " + ", ".join(pins))
    prefs = preferences(root)
    if prefs:
        rows.append("Preferences only: " + " / ".join(prefs[k] for k in OPTIONS))
    if phase != "production":
        rows.append(
            "Paused. Resume $new-game in this folder. Keep existing decisions in docs/Plan.md."
        )
    else:
        rows.append(
            "See docs/Project.md for current scope. Past tests do not verify new edits."
        )
        work = claims(root)
        rows.extend(f"{k} -> {v}" for k, v in work[:10])
        if len(work) > 10:
            rows.append(f"{len(work) - 10} more claims. Run studio.py tasks.")
        rows.extend(report_summary(root))
    return "\n".join(rows)
