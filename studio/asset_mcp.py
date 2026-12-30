"""Optional, read-only scene inventory over MCP stdio. Run with python -I -B."""

import importlib.util
import json
import os
import re
import subprocess
import time
from collections import Counter
from pathlib import Path


def sibling(name):
    # Isolated Python has no project import path. Load only these bundled files.
    spec = importlib.util.spec_from_file_location(
        name, Path(__file__).resolve().with_name(name + ".py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


mcp = sibling("mcp_server")
INFO = {"name": "studio_assets", "version": "1.0.0"}
INPUT = {"path": {"type": "string", "description": "Project-relative path with forward slashes."}}
TOOLS = [
    mcp.tool(
        "godot_scene", "Summarize a Godot .tscn file without running the engine.", INPUT, ["path"]
    ),
    mcp.tool(
        "blender_scene", "List saved data blocks in one .blend using local Blender.", INPUT, ["path"]
    ),
    mcp.tool("live_scene", "Read the latest fresh, opt-in Blender scene snapshot for this project."),
]


def godot_scene(path):
    lines = mcp.read_local(path, 8 * 1024 * 1024).decode("utf-8-sig").splitlines()
    if not any(line.lstrip().startswith("[gd_scene ") for line in lines[:20]):
        raise mcp.ToolError("Expected a Godot text scene header.")
    kinds = Counter()
    seen = Counter()
    sample = []
    for line in lines:
        section = re.match(r"\s*\[(node|connection|ext_resource|sub_resource)\s+", line)
        if not section:
            continue
        seen[section[1]] += 1
        if section[1] == "node":
            fields = dict(re.findall(r'\s(name|type|parent)="((?:[^"\\]|\\.)*)"', line))
            kind = fields.get("type") or ("instance" if " instance=" in line else "inherited")
            kinds[mcp.clean(kind)[:80]] += 1
            if len(sample) < 16:
                sample.append({k: mcp.clean(v)[:100] for k, v in fields.items()})
    if not sample:
        raise mcp.ToolError("Scene has no recognizable node headers.")
    return {"header_counts": dict(seen), "node_types": dict(kinds.most_common(32)), "sample": sample}


# Only the fixed inventory script runs. No data blocks are appended or linked.
INVENTORY = """
import bpy, json, sys
with bpy.data.libraries.load(sys.argv[-1]) as (source, unused):
    counts = {}
    for key in ('scenes','collections','objects','meshes','armatures','actions','materials'):
        items = getattr(source, key)
        counts[key] = {'count': len(items), 'sample': [name[:80] for name in items[:10]]}
print('STUDIO_DATA=' + json.dumps(counts))
"""


def blender_scene(path):
    absolute, _ = mcp.checked_file(path)
    binary = os.environ.get("STUDIO_BLENDER") or sibling("profiles").discover_tools(mcp.ROOT).get(
        "STUDIO_BLENDER"
    )
    if not binary or not Path(binary).is_absolute() or not Path(binary).is_file():
        raise mcp.ToolError("Set STUDIO_BLENDER to the absolute path of the Blender executable.")
    command = [
        binary,
        "--background",
        "--factory-startup",
        "--offline-mode",
        "--disable-autoexec",
        "--python-exit-code",
        "31",
        "--python-expr",
        INVENTORY,
        "--",
        str(absolute),
    ]
    proc = subprocess.run(
        command,
        cwd=Path(binary).parent,
        timeout=45,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    for line in proc.stdout.splitlines():
        if line.startswith(b"STUDIO_DATA="):
            return json.loads(line.split(b"=", 1)[1])
    raise mcp.ToolError("No Blender inventory was returned.")


def live_scene():
    try:
        record = mcp.load_json(".studio/blender/live.json")
    except FileNotFoundError:
        raise mcp.ToolError(
            "Start studio/blender_live.py in Blender on a saved project scene."
        ) from None
    timestamp = record.get("updated")
    if record.get("root") != str(mcp.ROOT):
        raise mcp.ToolError("Snapshot belongs to another project.")
    if type(timestamp) not in (int, float) or not 0 <= time.time() - timestamp <= 8:
        raise mcp.ToolError(
            "Snapshot expired. Restart the project bridge or wait for Blender to become responsive."
        )
    if record.get("paused"):
        raise mcp.ToolError("Bridge paused while the file has unsaved changes.")
    relative = mcp.validate_path(record.get("file"))
    if not relative.lower().endswith(".blend"):
        raise mcp.ToolError("Snapshot has no saved Blender project file.")
    mcp.checked_file(relative)
    return mcp.select(
        record, "file updated scene camera frame frame_start frame_end object_count active_object"
    )


def handle(name, args):
    try:
        if name == "live_scene" and not args:
            result = live_scene()
        else:
            if set(args) != {"path"} or name == "live_scene":
                raise mcp.ToolError("Provide exactly one project-relative path for saved assets only.")
            path = mcp.validate_path(args["path"])
            suffix = Path(path).suffix.lower()
            if name == "godot_scene" and suffix == ".tscn":
                result = godot_scene(path)
            elif name == "blender_scene" and suffix == ".blend":
                result = blender_scene(path)
            else:
                raise mcp.ToolError("Use a .tscn for godot_scene or a .blend for blender_scene.")
        message = json.dumps(result, ensure_ascii=False)
        return {"content": [{"type": "text", "text": message}], "isError": False}
    except mcp.ToolError as error:
        message = str(error)
    except subprocess.TimeoutExpired:
        message = "Blender inspection exceeded 45 seconds."
    except (OSError, subprocess.CalledProcessError, ValueError):
        message = "Could not inspect the asset. Check its path, file format and installed tool version."
    return {"content": [{"type": "text", "text": message}], "isError": True}


if __name__ == "__main__":
    mcp.serve(INFO, TOOLS, handle)
