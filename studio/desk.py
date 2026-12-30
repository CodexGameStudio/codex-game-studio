"""Local preferences, handoffs and single-owner task claims for the lead checkout."""

import json
import re
import sqlite3
import tomllib
from contextlib import closing

from .runner import ConfigError, load, require_production, write_json

OPTIONS = {
    "Interview": {
        "Guided": "Offer a handoff by question 10.",
        "Quick": "Ask at most three key questions, then propose all remaining decisions.",
        "Draft for me": "I delegate the remaining design decisions. Go straight to a proposed plan.",
    },
    "Engine": {
        key: (
            "Compare engines for the release, gameplay and art using official sources. No HTML default."
            if key == "Help me choose"
            else "Ask which other engine I prefer."
            if key == "Other"
            else f"Check my preference for {key} against my release goal."
        )
        for key in ("Help me choose", "Unity", "Godot", "Unreal Engine", "Web", "Other")
    },
    "Team": {
        "Studio chats": "After approval use one project. Only the director assigns work to recurring departments or temporary worker chats as needed. No subagents.",
        "Specialists as needed": "Only the director may propose temporary subagents for independent work after approval. Handle simple tasks directly.",
        "One chat": "Work in one chat without delegation.",
        "Departments": "Propose persistent department chats for recurring work. Only the director delegates. No subagents.",
        "Hybrid": "Propose department chats plus director-only subagents for bounded work after approval. Departments never delegate.",
    },
    "First goal": {
        "Director recommends": "Recommend a small first build to test the biggest risk.",
        "Playable loop": "First prove one playable loop with a failure and retry.",
        "Visual prototype": "First prove the look in one controllable scene.",
        "Technical prototype": "First test the riskiest technical assumption with a measurable target.",
    },
    "Reports": {
        "Concise": "Report changes, evidence and gaps briefly.",
        "Explain as we go": "Explain each milestone and test result in beginner-friendly language.",
    },
}
# Preserve the five-field file format used by 1.2 launchers and game scripts.
BASE_KEYS = tuple(OPTIONS)
TUNING = {
    "Reasoning": {
        "Match the task": "Match reasoning to risk. Handle simple work directly.",
        "Extra risk review": "Review edge cases and alternatives before high-impact or hard-to-reverse changes.",
        "Follow my settings": "Use my selected reasoning settings without suggesting changes.",
    },
    "Fast mode advice": {
        "No suggestions": "Do not enable or suggest Fast.",
        "When it helps": "Suggest Fast only when model response time delays useful work, never to speed up external builds.",
        "During iteration": "Suggest Fast during repeated interactive edits if available and useful.",
    },
    "Playtest evidence": {
        "Playable milestones": "Require playable milestone evidence.",
        "Every verification": "Require a playtest with evidence on every full verification. Use focused checks during iteration.",
    },
}
OPTIONS.update(TUNING)
DIRECTION = {
    "Destination": {
        "Undecided": "Clarify the release target before choosing.",
        "PC or Steam": "Target an installed PC game. Confirm operating systems and whether Steam is required.",
        "Website": "Target a game playable from a web link. Check browser and device limits.",
        "Mobile": "Target a mobile app. Confirm devices, stores and touch controls.",
        "Console": "Target a console release. Confirm platform access and export requirements.",
        "Multiple platforms": "Confirm target platforms and release order, then check cross-platform constraints.",
        "Private prototype": "Target a private prototype. Confirm what it should prove and how it will run.",
        "Other": "Clarify my specific release target before recommending an engine.",
    },
    "Priority": {
        "Balanced": "Use compact handoffs, focused checks and one integrated verification per build.",
        "Speed": "Shorten the path to a tested playable result. Defer optional polish.",
        "Quality": "Prioritize feel and presentation. Review player-facing changes against the approved direction.",
        "Full review": "Audit each change against scope, edge cases and regressions. Record evidence and gaps.",
        "Save usage": "Minimize usage. Read only relevant files, reuse evidence when valid and keep essential tests.",
    },
}
OPTIONS.update(DIRECTION)
VISUALS = {
    "View": {
        "Help me choose": "Recommend a camera and dimension.",
        **{
            v: f"Game view: {v}."
            for v in (
                "2D",
                "2D top-down",
                "2D side view",
                "2D isometric",
                "2D fixed screen",
                "2.5D",
                "3D",
                "3D first-person",
                "3D third-person",
                "3D top-down",
                "3D isometric",
                "3D free camera",
                "3D fixed camera",
                "VR",
            )
        },
        "Custom": "Use my custom view.",
    },
    "Art style": {
        "Help me choose": "Recommend an art style.",
        **{
            v: f"Art style: {v}."
            for v in (
                "Pixel art",
                "Hand-drawn",
                "Painted",
                "Flat vector",
                "Cartoon",
                "Comic book",
                "Low-poly",
                "Voxel",
                "Cel-shaded",
                "Stylized 3D",
                "Retro 3D",
                "Realistic",
                "Minimalist",
            )
        },
        "Custom": "Use my custom art style.",
    },
}
OPTIONS.update(VISUALS)
EDITABLE = ("Reports", *TUNING, "Priority")
FILES = (
    ("preferences.json", BASE_KEYS),
    ("production.json", TUNING),
    ("direction.json", DIRECTION),
    ("visuals.json", VISUALS),
)
# Keep the previous on-disk spelling for launchers embedded in 1.2/1.3 games.
LEGACY_DRAFT = "Let AI cook"
BIBLE = (
    "Write a full game bible in docs/Plan.md with gameplay, systems, content, visuals, release and acceptance tests for every feature ID. "
    "Map each ID exactly once across milestones M0 to M100. Check dependencies, exit tests and coverage both ways."
)
GUARD = "Follow my instructions. Flag assumptions. Never invent results."
APPROVAL = (
    "Separate my choices from proposals. Wait for explicit approval before building."
)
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
    saved = {}
    for filename, keys in FILES:
        path = local(root, filename)
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf8"))
        if isinstance(data, dict) and data.get("Interview") == LEGACY_DRAFT:
            data["Interview"] = "Draft for me"
        if (
            not isinstance(data, dict)
            or set(data) != set(keys)
            or any(
                not isinstance(v, str) or v not in OPTIONS[k] for k, v in data.items()
            )
        ):
            raise ConfigError("Unknown studio preferences. Check the launcher version.")
        saved.update(data)
    # Old embedded runners only recognize the team and first-build values they shipped with.
    extra = local(root, "launcher-compat.json")
    if saved and extra.is_file():
        data = json.loads(extra.read_text(encoding="utf8"))
        if isinstance(data, dict):
            for key, (current, previous) in COMPAT.items():
                if saved.get(key) == previous and data.get(key) == current:
                    saved[key] = current
    return {**DEFAULTS, **saved} if saved else {}


COMPAT = {
    "Team": ("Studio chats", "Departments"),
    "First goal": ("Director recommends", "Playable loop"),
}


def save_preferences(root, choices):
    if load(root).get("workspace") != "project":
        raise ConfigError("Choose an initialized game project.")
    preferences(root)
    if choices.keys() != OPTIONS.keys() or any(
        v not in OPTIONS[k] for k, v in choices.items()
    ):
        raise ConfigError("Select one option for each setting.")
    old_desk = root / "studio/desk.py"
    legacy = {}
    source = None
    if old_desk.is_file() and old_desk.resolve() == old_desk:
        source = old_desk.read_bytes()
        if b"Director recommends" not in source:
            legacy = {
                key: current
                for key, (current, _) in COMPAT.items()
                if choices[key] == current
            }
    sidecar = local(root, "launcher-compat.json")
    for filename, keys in FILES:
        path = local(root, filename)
        path.parent.mkdir(exist_ok=True)
        values = {k: choices[k] for k in keys}
        for key in legacy.keys() & values.keys():
            values[key] = COMPAT[key][1]
        if (
            values.get("Interview") == "Draft for me"
            and source is not None
            and b"Draft for me" not in source
        ):
            values["Interview"] = LEGACY_DRAFT
        write_json(path, values)
    if legacy or sidecar.exists():
        write_json(sidecar, legacy)


def prompt(choices, concept, phase, visuals=""):
    guidance = " ".join(OPTIONS[k][choices[k]] for k in EDITABLE) + " " + GUARD
    if phase == "review":
        return (
            "$new-game Resume my pending review. Keep my answers. Discuss revisions before making changes. Wait for explicit approval. "
            + guidance
        )
    if phase == "production":
        return (
            "Read the current studio brief and approved milestone. Follow approved staffing. "
            "Respect my model and speed settings. Report only verified results and flag gaps. "
            + guidance
        )
    return (
        "$new-game\n"
        + " ".join(
            opts[choices[k]]
            for k, opts in OPTIONS.items()
            if k != "Destination" or choices["Engine"] == "Help me choose"
        )
        + f" {BIBLE} {GUARD} {APPROVAL}\n\n"
        + (f"Visual direction: {visuals.strip()}\n" if visuals.strip() else "")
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
    # Failures must stay visible even if a pipeline has more than six steps.
    visible = sorted(steps, key=lambda step: step.get("status") == "passed")[:6]
    for s in visible:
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
    elif not any(s.get("name") == "playtest" and s.get("evidence") for s in steps):
        rows.append("Playtest has no recorded evidence.")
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
        (agents, "max_concurrent_threads_per_session", "session limit"),
        (agents, "max_threads", "thread limit"),
        (config, "service_tier", "service tier"),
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
    prefs = preferences(root) or (
        DEFAULTS
        if cfg.get("workspace") == "project" and phase == "questionnaire"
        else {}
    )
    if prefs:
        rows.append(
            "Preferences: "
            + " / ".join(
                prefs[k]
                for k in OPTIONS
                if k != "Destination" or prefs["Engine"] == "Help me choose"
            )
        )
        if phase == "production":
            rows.extend(
                OPTIONS[k][prefs[k]] for k in EDITABLE if prefs[k] != DEFAULTS[k]
            )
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
