# Game studio

This is the reusable template. Keep Driftlight as the example. For a new title, confirm the user's destination and install the workflow once with `python studio.py init "<destination>"` only when asked to create that workspace. Open the resulting project in Codex for $new-game. Never infer a game engine from this demo.

## Studio workflow

The main Codex chat leads one player-visible outcome at a time. Respect the existing engine, version, art direction, edits and saves. Follow current project instructions and the user's scope.

- Read the workspace and phase in studio.json first. For a new game concept or a project in questionnaire or review, use $new-game before $engine-setup or $game-slice. Interview the user, present the complete plan and wait for explicit approval of that revision. Until then allow only read-only discovery, docs/Plan.md and the studio review command. No implementation, tool configuration, asset generation, chats, delegation, editor writes or worktrees.
- For an approved milestone or changes to an existing game use $game-slice. Read docs/Project.md and the relevant files only. Honor approved decisions in docs/Plan.md. Ask before changing the game root, engine, target, creative direction, staffing permissions or agreed scope.
- For tool setup use $engine-setup. Run `python studio.py doctor` from the project root. Commands and checks live in studio.json. Read docs/Engines.md only for the affected engine.
- Optimize time to a working, verified result. Handle straightforward edits directly. Spend extra reasoning on difficult or risky decisions. Preserve important tests and visual checks even when they take longer.
- Follow the approved staffing plan. Delegate independent work that shortens delivery or catches a distinct risk. Choose game_designer, gameplay_engineer, technical_artist, playtester, performance_engineer or build_engineer as needed. Give each a distinct output, relevant context and a stopping point. Reuse an existing owner for follow-ups. Avoid duplicate investigations.
- Use separate worktrees for concurrent edits. One writer per live editor, shared scene or binary asset. Parallelize other work while a build runs. The lead integrates and reruns affected tests.
- For gameplay changes use $verify-gameplay. Run `python studio.py run check` during iteration and `python studio.py verify` before handoff. For a playable milestone use $verify-milestone. Inspect the player route and any affected visuals. Never count the example as a test of another game.
- Prefer project commands for repeatable work. Use game_studio MCP for concise results. Use editor or asset MCP when it provides relevant state or an operation. Confirm the connected project before writing. Keep full logs and captures in .studio.
- Report how to play, what changed, evidence and untested limits. Keep durable decisions in docs/Project.md. Do not publish, push or overwrite unrelated work without permission.
