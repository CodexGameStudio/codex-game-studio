# Connect the project’s engine

For a blank game, [start with the questionnaire](Studio.md#start-from-the-template). The approved plan selects a profile. Codex creates the engine files in the same project and wires up real checks after approval.

For an existing game, run from the template in PowerShell. Replace the example folder with the game’s actual root, which contains its engine descriptor.

```powershell
python studio.py init 'C:\Games\MyGame' --engine auto
Set-Location 'C:\Games\MyGame'
python studio.py doctor
python studio.py verify
```

Use `--engine unreal`, `unity`, `godot`, `blender`, `web` or `custom` for a specific profile. Auto detection looks at the root only. Existing games with conflicting engines fall back to custom. In an empty folder an engine argument is a suggestion for the interview. For production, `python studio.py configure --engine auto` regenerates `studio.json` and saves a local backup. Review any custom commands before replacing them. Only run trusted projects.

## What each profile actually verifies

| Profile | `python studio.py run check` | `python studio.py run playtest` |
|---|---|---|
| Unreal | Project asset validation via the Data Validation commandlet | Editor Automation tests whose names start with `Project.` and an exported JSON report |
| Unity | Edit Mode tests and an NUnit XML report | Play Mode tests and an NUnit XML report |
| Godot 4 | Headless resource import, with an error scan | Your project’s headless `tests/playtest.gd`, with exit status and a fresh evidence file |
| Blender | Open one scene with embedded auto-execution disabled. Require a nonempty active scene and record object and mesh counts | Optional project script |
| Web | First existing npm script from `test:unit`, `test:ci`, `test`, `check`, otherwise `tests/check.py` | First existing script from `playtest`, `test:e2e`, `test:browser`, otherwise optional project script |
| Custom | `tests/check.py` or your configured command | Optional project script |

The `verify` pipeline runs the configured check and playtest steps in order. Review its contents in `studio.json`. A project with only `check` configured can pass without exercising gameplay. The studio cannot infer project-specific assertions. Missing required tools, scripts or reports prevent the relevant step from passing.

## Finding your editors

The runner reads local executable paths at run time. To override one for this PowerShell session, set its variable to the absolute path of the executable. Change paths that differ on your machine.

```powershell
$env:STUDIO_GODOT = 'C:\Tools\Godot\Godot_v4.8-stable_win64_console.exe'
$env:STUDIO_UNITY_EDITOR = 'C:\Program Files\Unity\Hub\Editor\6000.6.0f1\Editor\Unity.exe'
$env:STUDIO_UNREAL_EDITOR = 'C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$env:STUDIO_BLENDER = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
```

Only set the variables you need. A separate desktop process may need its own environment. For a persistent project-only path, add the relevant key to the Git-ignored `.studio/local.json` file. A shell variable wins over that file, followed by automatic discovery. [MCP configuration](MCP.md) is separate from batch testing.

```json
{"STUDIO_GODOT":"C:/Tools/Godot/Godot_v4.8-stable_win64_console.exe"}
```

### Unreal

Use a folder with one `.uproject`, or one named after the folder. Compile the Editor target first for a native project. The Windows discovery routine checks registered builds and standard Epic Games locations against `EngineAssociation`. For a custom build, set the editor path directly.

Enable the [Data Validation plugin](https://dev.epicgames.com/documentation/unreal-engine/data-validation-in-unreal-engine). Its commandlet checks the rules available in your project. The [Automation command](https://dev.epicgames.com/documentation/en-us/unreal-engine/run-automation-tests-in-unreal-engine) targets UE 5.9. If your tests use another namespace, edit `StartsWith:Project.` in the playtest command. Require an actual project test that uses the relevant player controls. The runner checks `Automation/index.json` for failures, incomplete tests and zero passes. The offscreen, muted editor run cannot verify audio, a packaged build or target performance.

For live editor discovery, enable [Unreal MCP](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor) and a narrow plugin such as `AutomationTestToolset` in the test project. An editor launched with `-ModelContextProtocolStartServer -ModelContextProtocolPort=8010` needs a matching `python studio.py mcp enable unreal_editor --port 8010` before opening a fresh Codex chat. Pick an unused port per instance and keep it local. Ask Codex to list toolsets before making changes. Epic’s tool-search mode normally exposes four entry points, including `list_toolsets`. Additional built-in toolsets may appear even with All Toolsets disabled.

After discovery, run your project's separate automation tests and review their reports.

### Unity

Use the folder containing `Assets` and `ProjectSettings/ProjectVersion.txt`. The runner looks for the pinned editor version under Unity Hub. Keep a valid editor license, restore packages and close the same project in other editor instances before running batch tests. The `unity` CLI and `Unity.exe` editor are distinct programs. These profiles launch the editor directly.

Add test assemblies and at least one passing test for each configured mode under the [Unity Test Framework](https://docs.unity3d.com/Packages/com.unity.test-framework@1.4/manual/reference-command-line.html). Each step writes its own `editor.log` and `results.xml`. For player builds, add the game’s build command and a player test separately.

### Godot

Install the Godot version selected for your game. Put `godot4` or `godot` on PATH, or set `STUDIO_GODOT` to the absolute path of its executable. C# projects need the matching .NET edition. [Godot downloads](https://godotengine.org/download/)

The [Godot CLI](https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html) imports resources first. Use this `tests/playtest.gd` as an example for a 2D game. It expects `res://main.tscn`, a direct `Player` child of type `Node2D`, and immediate movement to the right when the Right key is pressed. Adapt the scene, node, timing and assertion to your game. Preserve existing project tests.

```gdscript
extends SceneTree

func _initialize():
    call_deferred("check_movement")

func check_movement():
    if change_scene_to_file("res://main.tscn") != OK:
        quit(1)
        return
    await scene_changed
    var player = current_scene.get_node_or_null("Player") as Node2D
    if not player:
        quit(1)
        return
    var before = player.position.x
    var key := InputEventKey.new()
    key.keycode = KEY_RIGHT
    key.pressed = true
    Input.parse_input_event(key)
    await physics_frame
    await process_frame
    key.pressed = false
    Input.parse_input_event(key)
    var after = player.position.x
    if after <= before:
        push_error("Player did not move right")
        quit(1)
        return
    var report := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
    if report == null:
        quit(1)
        return
    report.store_string(JSON.stringify({"before": before, "after": after}))
    report.close()
    quit(0)
```

Use a separate rendered run to judge visual output. The runner requires a nonempty `playtest.json` and a successful exit. The script itself determines whether gameplay passed. For another testing framework, replace the command and its evidence rule together.

### Blender

Use one root `.blend` file or name the entry file `scene.blend` when multiple files are present. The built-in check writes `scene.json` without saving the source file. Add project-specific checks for mesh scale, pivots, bones, materials and export round trips as needed. A scene containing only a camera still passes the nonempty check.

### Web and custom engines

For an existing web game, use its own dependency lockfile and approved package manager. The [npm commands](https://docs.npmjs.com/cli/npm-run/) use existing scripts and do not install dependencies. If the project uses another package manager, replace `npm` in `studio.json`. Use commands that exit after one run. Add a browser test that drives real controls and produces relevant evidence.

For other engines and tools, configure [the runner](Runner.md) directly. The default `tests/check.py` must implement a real check and exit nonzero on failure. Optional `tests/playtest.py` and `tests/build.py` are recognized during profile generation when those command names are free. Existing web `build` scripts also register a separate `python studio.py run build` command. Wire native packaging for your platform separately. Reconfigure after adding entry scripts or edit `studio.json` by hand.
