"""Generate portable command profiles. Detection never launches an editor."""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

ENGINES = ("unreal", "unity", "godot", "blender", "web", "custom")


def _json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _files(root: Path, pattern: str) -> list[Path]:
    return sorted(p for p in root.glob(pattern) if p.is_file() and not p.name.startswith("."))


def detect(project: Path) -> str:
    """Prefer an engine project over its asset sources and auxiliary JS files."""
    project = Path(project)
    markers = {
        "unreal": bool(_files(project, "*.uproject")),
        "unity": (project / "Assets").is_dir()
        and (project / "ProjectSettings/ProjectVersion.txt").is_file(),
        "godot": (project / "project.godot").is_file(),
    }
    found = [engine for engine, present in markers.items() if present]
    if found:
        return found[0] if len(found) == 1 else "custom"
    package = _json(project / "package.json")
    dependencies = {
        k
        for field in ("dependencies", "devDependencies")
        if isinstance(package.get(field), dict)
        for k in package[field]
    }
    if (
        (project / "index.html").is_file()
        or (project / "public/index.html").is_file()
        or dependencies & {"phaser", "three", "vite", "pixi.js", "@babylonjs/core", "playcanvas"}
    ):
        return "web"
    return "blender" if _files(project, "*.blend") else "custom"


def _latest(paths) -> Path | None:
    def version(path):
        return tuple(int(x) for x in re.findall(r"\d+", str(path)))

    return max((p for p in paths if p.is_file()), key=version, default=None)


def _unity_editor(project: Path | None) -> Path | None:
    version = "*"
    if project:
        version_file = project / "ProjectSettings/ProjectVersion.txt"
        if version_file.is_file():
            match = re.search(
                r"(?m)^m_EditorVersion:\s*([a-zA-Z0-9.]+)\s*$",
                version_file.read_text(encoding="utf-8-sig", errors="replace"),
            )
            if not match or not re.match(r"^\d", match[1]):
                return None
            version = match[1]
    # The separate Unity CLI also installs a program called unity.exe.
    if sys.platform == "win32":
        hub = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Unity/Hub/Editor"
        return _latest(hub.glob(f"{version}/Editor/Unity.exe"))
    if sys.platform == "darwin":
        return _latest(
            Path("/Applications/Unity/Hub/Editor").glob(f"{version}/Unity.app/Contents/MacOS/Unity")
        )
    return _latest((Path.home() / "Unity/Hub/Editor").glob(f"{version}/Editor/Unity"))


def _windows_build(association: str) -> Path | None:
    import winreg

    key_name = r"Software\Epic Games\Unreal Engine\Builds"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_name) as key:
            directory = winreg.QueryValueEx(key, association)[0]
            if isinstance(directory, str):
                return Path(directory)
    except OSError:
        pass
    return None


def _unreal_editor(project: Path | None) -> Path | None:
    files = _files(project, "*.uproject") if project else []
    association = _json(files[0]).get("EngineAssociation", "") if len(files) == 1 else ""
    if not isinstance(association, str) or not re.fullmatch(r"[\w.{}-]*", association):
        return None
    if sys.platform == "win32":
        suffix = "Engine/Binaries/Win64/UnrealEditor-Cmd.exe"
        if association:
            registered = _windows_build(association)
            if registered and (registered / suffix).is_file():
                return registered / suffix
        for base in (Path(os.environ.get("ProgramFiles", r"C:\Program Files")), Path.home()):
            found = _latest((base / "Epic Games").glob(f"UE_{association or '*'}/{suffix}"))
            if found:
                return found
    elif sys.platform == "darwin":
        return _latest(
            Path("/Users/Shared/Epic Games").glob(
                f"UE_{association or '*'}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
            )
        )
    if not association:
        editor = shutil.which("UnrealEditor-Cmd") or shutil.which("UnrealEditor")
        if editor:
            return Path(editor)
    return None


def discover_tools(project: Path | None = None) -> dict[str, str]:
    """Local executable defaults. Keep these out of the generated JSON."""
    project = Path(project) if project else None
    blender = shutil.which("blender")
    if not blender and sys.platform == "win32":
        base = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        blender = _latest((base / "Blender Foundation").glob("Blender */blender.exe"))
    elif not blender and sys.platform == "darwin":
        blender = Path("/Applications/Blender.app/Contents/MacOS/Blender")
    local_godot = project / ".studio/tools/godot" if project else None
    godot = (
        next(
            (
                local_godot / name
                for name in ("Godot_v4.8-stable_win64_console.exe", "Godot_v4.8-stable_win64.exe")
                if (local_godot / name).is_file()
            ),
            None,
        )
        if local_godot and sys.platform == "win32"
        else None
    )
    choices = {
        "STUDIO_UNREAL_EDITOR": _unreal_editor(project),
        "STUDIO_UNITY_EDITOR": _unity_editor(project),
        "STUDIO_BLENDER": blender,
        "STUDIO_GODOT": godot or shutil.which("godot4") or shutil.which("godot"),
    }
    return {
        name: str(Path(path).resolve())
        for name, path in choices.items()
        if path and Path(path).is_file()
    }


def _descriptor(project: Path, extension: str, fallback: str) -> str:
    candidates = _files(project, f"*.{extension}")
    names = [p.name for p in candidates]
    if len(names) > 1 and fallback not in names:
        raise ValueError(
            f"Multiple .{extension} files found. Select a project folder with "
            f"one entry file or provide the default {fallback}."
        )
    name = names[0] if len(names) == 1 else fallback
    if any(ch in name for ch in "{}\n\r"):
        raise ValueError(f"Unsupported descriptor filename: {name!r}")
    return name


def _unreal(project: Path) -> dict:
    file = _descriptor(project, "uproject", project.name + ".uproject")
    base = [
        "{env:STUDIO_UNREAL_EDITOR}",
        "{root}/" + file,
        "-unattended",
        "-nop4",
        "-nosplash",
        "-nosound",
        "-stdout",
        "-FullStdOutLogOutput",
    ]
    return {
        "check": {
            "argv": base + ["-run=DataValidation"],
            "requires": [file],
            "timeout": 1800,
            "fail_if_output": ["Error:"],
        },
        "playtest": {
            "argv": base
            + [
                "-RenderOffscreen",
                "-ExecCmds=Automation RunTest StartsWith:Project.;Quit",
                "-ReportExportPath={out}/Automation",
            ],
            "requires": [file],
            "timeout": 2700,
            "evidence": ["Automation/index.json"],
            "verify": "unreal-json",
        },
    }


def _unity() -> dict:
    # Do not pass -quit. The Unity Test Framework must finish writing its report.
    return {
        key: {
            "argv": [
                "{env:STUDIO_UNITY_EDITOR}",
                "-batchmode",
                "-projectPath",
                "{root}",
                "-runTests",
                "-testPlatform",
                mode,
                "-testResults",
                "{out}/results.xml",
                "-logFile",
                "{out}/editor.log",
            ],
            "requires": ["ProjectSettings/ProjectVersion.txt"],
            "evidence": ["results.xml"],
            "verify": "unity-xml",
            "timeout": 1800,
        }
        for key, mode in (("check", "EditMode"), ("playtest", "PlayMode"))
    }


def _godot() -> dict:
    base = ["{env:STUDIO_GODOT}", "--path", "{root}"]
    return {
        "check": {
            "argv": base + ["--headless", "--import"],
            "requires": ["project.godot"],
            "timeout": 900,
            "fail_if_output": ["ERROR:"],
        },
        "playtest": {
            "argv": base
            + ["--headless", "--script", "res://tests/playtest.gd", "--", "{out}/playtest.json"],
            "requires": ["project.godot", "tests/playtest.gd"],
            "timeout": 180,
            "evidence": ["playtest.json"],
            "fail_if_output": ["ERROR:"],
        },
    }


def _blender(project: Path) -> dict:
    file = _descriptor(project, "blend", "scene.blend")
    # Only inspect data. The explicit expression never saves or exports the source file.
    expression = (
        "import bpy,json,sys,pathlib;"
        "scene=bpy.context.scene;"
        "len(scene.objects)>0 or sys.exit(2);"
        "summary=dict(scene=scene.name,objects=len(scene.objects),"
        "meshes=sum(obj.type=='MESH' for obj in scene.objects));"
        "pathlib.Path(sys.argv[-1]).write_text(json.dumps(summary),encoding='utf-8');"
        "print(json.dumps(summary))"
    )
    return {
        "check": {
            "argv": [
                "{env:STUDIO_BLENDER}",
                "--background",
                "--factory-startup",
                "--disable-autoexec",
                "{root}/" + file,
                "--python-exit-code",
                "1",
                "--python-expr",
                expression,
                "--",
                "{out}/scene.json",
            ],
            "requires": [file],
            "timeout": 300,
            "evidence": ["scene.json"],
        }
    }


def _scripts(engine: str, project: Path) -> dict:
    commands = {}
    if engine == "web":
        scripts = _json(project / "package.json").get("scripts", {})
        for command, choices in {
            "check": ("test:unit", "test:ci", "test", "check"),
            "playtest": ("playtest", "test:e2e", "test:browser"),
            "build": ("build",),
        }.items():
            if not isinstance(scripts, dict):
                break
            script = next(
                (s for s in choices if isinstance(scripts.get(s), str) and scripts[s].strip()), None
            )
            if script:
                commands[command] = {
                    "argv": ["npm", "run", script],
                    "requires": ["package.json"],
                    "timeout": 600,
                }
    return commands


def make_profile(engine: str, project: Path) -> dict:
    """Return a portable profile. Nothing is installed or written by this call."""
    project = Path(project).resolve()
    if engine == "auto":
        engine = detect(project)
    if engine not in ENGINES:
        raise ValueError(f"Unknown engine {engine!r}. Choose {', '.join(ENGINES)}.")
    if engine == "unreal":
        commands = _unreal(project)
    elif engine == "unity":
        commands = _unity()
    elif engine == "godot":
        commands = _godot()
    elif engine == "blender":
        commands = _blender(project)
    else:
        commands = _scripts(engine, project)
    for key in ("check", "playtest", "build"):
        script = f"tests/{key}.py"
        if key not in commands and (key == "check" or (project / script).is_file()):
            commands[key] = {
                "argv": ["{python}", script],
                "requires": [script],
                "timeout": 1800 if key == "build" else 300,
            }
    return {"engine": engine, "name": project.name or "Game", "commands": commands}
