# Game studio

This is the reusable template. Keep Driftlight as the example. For a new title, confirm the user's destination and install the workflow once with `python studio.py init "<destination>"` only when asked to create that workspace. Open the resulting project in Codex for $new-game. Never infer a game engine from this demo.

## Studio workflow

Lead one player-visible outcome at a time. Preserve existing work, saves and agreed direction.

- Start with `python studio.py brief` for phase, preferences, assignments and past checks. Check studio.json and relevant scope. Quick requests at most three decisions. Let AI cook delegates planning only.
- For new games, questionnaire or review use $new-game. Until explicit approval of the current plan allow only read-only discovery, docs/Plan.md and review. No implementation, setup, delegation, chats or worktrees.
- For approved development use $game-slice and docs/Project.md. Honor docs/Plan.md. Ask before changing scope, folder, engine, target, art or staffing. Use $engine-setup and `python studio.py doctor` for setup.
- Handle simple work directly. Delegate approved independent work only when useful. One writer per live editor, shared scene or binary. Use separate worktrees. The director checks `python studio.py tasks` in the lead checkout, runs `python studio.py claim task-name owner-name` before assignment and `python studio.py release task-name owner-name` after integration and testing or cancellation. Reuse owners on conflict.
- Use $verify-gameplay, `python studio.py run check` and `python studio.py verify`. For playable milestones use $verify-milestone and `python studio.py verify --require-playtest` instead of ordinary verify. Inspect gameplay, visuals and failures. Disclose missing evidence. Never count the demo as another game's test.
- Prefer game_studio MCP or `python studio.py latest --short` for summaries. Confirm the project before editor writes. Keep logs in .studio and decisions in docs/Project.md. Report controls, results and limits. Never publish, push or overwrite unrelated work without permission.
