# Connect only the tools the game uses

Project settings live in `.codex/config.toml`. Review them before trusting the game folder in Codex. Run commands from the game folder using `python` or `python3` as installed. The first two commands list and test the configured tools. Enable or disable optional integrations after approving production, then start a fresh Codex chat.

```powershell
python studio.py mcp list
python studio.py mcp test
python studio.py mcp enable studio_assets
python studio.py mcp disable studio_assets
```

`mcp test` exercises the two bundled Python servers directly, including the optional server while it is switched off in Codex. It does not start external editors or change settings. A configured server is only usable when it is connected and the required tools are present.

| Connection | How to use it |
|---|---|
| `game_studio` | Enabled in all profiles. Read the project status, latest test results and bounded evidence such as screenshots. Run checks through the local CLI. [Tools and limits](MCP-server.md). |
| `studio_assets` | Enabled when adopting Blender and Godot projects. For a blank game, enable it after approval if useful. Saved Blender inventory, read-only live Blender snapshots and saved Godot scene structure. [Start the Blender publisher](Assets.md). |
| `playwright` | `python studio.py mcp enable playwright` for interactive browser inspection. Uses Microsoft's Playwright MCP package via npx with an isolated headless browser. The generated configuration selects Edge on Windows and Chrome elsewhere. Install the browser and allow npm access if needed. [Playwright MCP](https://github.com/microsoft/playwright-mcp). |
| `unity_editor` | `python studio.py mcp enable unity_editor` from a Unity project root. The template uses `unity mcp --project-path .`. For editor actions, use [Unity Pipeline](https://docs.unity.com/en-us/unity-cli/unity-pipeline/unity-pipeline-package) in a compatible Unity 6 project and wait for compilation. Check `unity --json status --project-path .` and `unity --json list --project-path .`. An idle Editor or missing package may leave the tool list empty. Close the project before launching a second batch Editor against the same files. |
| `unreal_editor` | In a UE 5.9 project enable [Epic's experimental Unreal MCP](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor) and the necessary toolset plugins. Restart the editor. Use `python studio.py mcp enable unreal_editor --port 8000` to match its loopback server. Only use an editor you control. Keep the listener on 127.0.0.1. Use a different port for each editor and serialize edits. |

For any connection, check the project and perform a harmless read before writing. If you use the Unreal Assistant panel, it can provide its own editor connection. Avoid duplicate servers. Run `python studio.py mcp disable NAME` to remove an optional server from future sessions. Removing a client does not stop your editor.

[Codex MCP settings](https://learn.chatgpt.com/docs/extend/mcp) · [Unity CLI server guidance](https://docs.unity.com/en-us/unity-cli/replace-mcp-server-unity-cli)
