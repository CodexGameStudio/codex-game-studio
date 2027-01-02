---
name: engine-setup
description: Set up a new engine, adopt an existing game, diagnose studio commands or choose a project-specific MCP integration.
---

# Engine Setup

Read studio.json first. The Director dispatches this work to a build owner after approval. The assigned build owner executes the relevant steps. For questionnaire, review or a new game concept, route to $new-game and stop setup until the user approves the plan. For an existing game, keep the current project and engine. A missing editor descriptor or test is never a reason to create another game folder.

Run `python studio.py doctor` in the intended root. Inspect the engine marker, exact version, target and existing testing conventions. Preserve any existing user scripts. Check docs/Engines.md for the selected engine.

After approval, scaffold the chosen engine in the current project. Preserve the studio files. If an editor needs an empty folder, stage its scaffold in a disposable location and merge only nonconflicting files here. Confirm the project identity and version. If blocked, report options and await the user's decision before switching platforms or engines. Review studio.json and custom commands before using configure, which backs up and replaces that file.

Map a fast check and a real gameplay path using docs/Runner.md. Require failure exit codes and fresh evidence. Exercise both a passing case and a deliberate failing input in an isolated fixture when practical.

Check `python studio.py mcp list`. Prefer a project script for routine actions. For a missing capability read docs/MCP.md, connect the smallest relevant toolset and verify project identity and a read before an edit. Report which tools were actually tested.
