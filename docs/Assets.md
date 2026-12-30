# Inspect Blender and Godot assets

Use `studio_assets` when checking a scene benefits from its structure. The server is optional. From the project root, run `python studio.py mcp enable studio_assets`, then start a new Codex session. Enable it only in a trusted project. Use `python studio.py mcp disable studio_assets` to turn off the integration. Stop a running Blender publisher separately.

| Tool | Input | Result |
|---|---|---|
| `godot_scene` | `{"path":"Scenes/Harbor.tscn"}` | Counts scene headers, node types, connections and resources. Samples up to 16 node headings. No Godot install is needed. |
| `blender_scene` | `{"path":"Art/Harbor.blend"}` | Starts background Blender and lists counts and sample names of saved scenes, collections, objects, meshes, armatures, actions and materials. |
| `live_scene` | `{}` | Reads a fresh snapshot of the current scene, frame, frame range, camera, active object and object count from the optional local publisher below. |

Replace the example paths with saved project files. Use forward slashes, plain filenames and no linked files. Godot reads a [text scene](https://docs.godotengine.org/en/stable/engine_details/file_formats/tscn.html) up to 8 MiB. Header counts describe the saved file. Inherited or nested scenes may contain additional runtime nodes. The tool does not run scripts or resolve dependencies.

The Blender inventory uses a fixed [data library lookup](https://docs.blender.org/api/main/bpy.types.BlendDataLibraries.html) with factory startup, offline mode and auto-execution disabled. It appends no data and accepts no user-supplied code. It needs Blender with those flags available. Use trusted files only. For a custom installation, provide the absolute Blender executable via `STUDIO_BLENDER` in the server’s environment. Neither scene inventory verifies rendering or gameplay.

## Optional Blender snapshot publisher

Open a saved `.blend` file inside the project. Use one Blender publisher per project. In Blender's Python Console, run the following with the absolute path to your game's copy of `studio/blender_live.py`.

```python
import runpy
_ = runpy.run_path(r"C:\Games\MyGame\studio\blender_live.py")
```

Alternatively, launch the saved file and publisher together. This PowerShell example assumes a project with the referenced file and Blender 5.3.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --disable-autoexec '.\Art\Harbor.blend' --python (Resolve-Path '.\studio\blender_live.py').Path
```

Ask Codex to call `live_scene`. The publisher writes only `.studio/blender/live.json` through a temporary file every two seconds. It changes no scene data and sends no network requests. If Blender reports unsaved changes, it publishes a paused status. No editing commands travel back to Blender. Snapshots older than eight seconds or belonging to a different project are rejected. An unresponsive editor may cause a snapshot to expire.

**To stop**, run the same Python Console snippet again or close Blender. Loading another file also stops the timer. The last snapshot expires automatically. The publisher is temporary and installs no add-on.

For a local smoke test in the template, run the following in PowerShell. The opt-in test creates a temporary scene, inspects it in Blender, publishes one headless snapshot and checks that the source timestamp is unchanged.

```powershell
$env:STUDIO_TEST_BLENDER = '1'
python -B -m unittest -v tests.test_assets
```
