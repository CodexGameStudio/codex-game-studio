"""Run from a trusted on-disk path in Blender. Run again to stop the timer."""

import json
import os
import stat
import time
from pathlib import Path
from tempfile import NamedTemporaryFile

import bpy

ROOT = Path(__file__).resolve().parent.parent
KEY = "game_studio_timer:" + str(ROOT)


def publish():
    # Never save, open, select, evaluate, or otherwise edit the artist's work.
    if not bpy.data.is_saved:
        raise ValueError("Open a saved .blend inside this game project first.")
    file = Path(bpy.data.filepath).resolve(strict=True)
    if not file.is_relative_to(ROOT) or file.suffix.lower() != ".blend":
        raise ValueError("The open .blend is outside the game project.")
    payload = {"root": str(ROOT), "updated": time.time(), "paused": bpy.data.is_dirty}
    if not payload["paused"]:
        scene = bpy.context.scene
        obj = bpy.context.view_layer.objects.active
        payload.update(
            file=file.relative_to(ROOT).as_posix(),
            scene=scene.name,
            camera=scene.camera.name if scene.camera else None,
            active_object=obj.name if obj else None,
            frame=scene.frame_current,
            frame_start=scene.frame_start,
            frame_end=scene.frame_end,
            object_count=len(scene.objects),
        )

    folder = ROOT
    for name in (".studio", "blender"):
        folder /= name
        folder.mkdir(exist_ok=True)
        mode = folder.lstat()
        if (
            not stat.S_ISDIR(mode.st_mode)
            or folder.resolve() != folder
            or getattr(mode, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError("Studio output must be a regular directory inside the project.")
    # Atomic replacement prevents an MCP reader from observing a half-written payload.
    with NamedTemporaryFile("w", encoding="utf-8", dir=folder, delete=False) as temp:
        json.dump(payload, temp)
    try:
        os.replace(temp.name, folder / "live.json")
    finally:
        Path(temp.name).unlink(missing_ok=True)


def update():
    try:
        publish()
        return 2.0
    except (OSError, ValueError, RuntimeError, AttributeError) as error:
        print("Studio scene snapshot stopped.", error)
        return None


def toggle():
    timers = bpy.app.timers
    state = bpy.app.driver_namespace
    prior = state.pop(KEY, None)
    if prior and timers.is_registered(prior):
        timers.unregister(prior)
        print("Studio scene snapshots stopped.")
        return
    publish()
    if not bpy.app.background:
        timers.register(update, first_interval=2.0, persistent=False)
        state[KEY] = update
        print("Studio scene snapshots enabled. Run this file again to stop.")


toggle()
