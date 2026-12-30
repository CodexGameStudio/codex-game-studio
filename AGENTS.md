# Game studio

This is the reusable template. Keep Driftlight as the example. For a new title, confirm the user's destination and install the workflow once with `python studio.py init "<destination>"` only when asked to create that workspace. Open the resulting project in Codex for $new-game. Never infer a game engine from this demo.

## Studio workflow

Lead one player-visible outcome at a time. Optimize for time to verified, high-quality gameplay. Spend effort where it improves the result. Never trade required checks for lower usage. Preserve existing work, saves and agreed direction.

- Start with `python studio.py brief` for phase, preferences, assignments and past checks. Check studio.json and relevant scope. Quick requests at most three decisions. Let AI cook delegates planning only.
- For new games, questionnaire or review use $new-game. Until explicit approval of the current plan allow only read-only discovery, docs/Plan.md and review. No implementation, setup, delegation, chats or worktrees.
- For approved development use $game-slice and docs/Project.md. Honor docs/Plan.md. Ask before changing scope, folder, engine, target, art or staffing. Use $engine-setup and `python studio.py doctor` for setup.
- Preserve the user's model, effort and speed settings. Keep obvious edits direct. Invest deeper reasoning in architecture, data loss, tricky failures and measured bottlenecks. Suggest Fast only when supported and response latency matters. Do not claim a setting changed without confirmation.
- Handle simple work directly. After staffing approval, parallelize independent deliverables when the expected time saved or distinct risk justifies coordination. No additional concurrency cap. Use persistent chats for recurring ownership and temporary specialists for bounded work. Avoid duplicate context, idle assignments and duplicate builds. Reuse verified work unless inputs changed. One writer per live editor, shared scene or binary. Use separate worktrees. The director checks `python studio.py tasks` in the lead checkout, runs `python studio.py claim task-name owner-name` before assignment and `python studio.py release task-name owner-name` after integration and testing or cancellation. Reuse owners on conflict.
- Use $verify-gameplay, `python studio.py run check` and `python studio.py verify`. For playable milestones use $verify-milestone and `python studio.py verify --require-playtest` instead of ordinary verify. Inspect gameplay, visuals and failures. Disclose missing evidence. Never count the demo as another game's test.
- Prefer game_studio MCP or `python studio.py latest --short` for summaries. Confirm the project before editor writes. Keep logs in .studio and decisions in docs/Project.md. Distinguish planned, implemented and tested work. Cite changed files, actual checks and untested limits. Never invent features, agents, timings or savings. Never publish, push or overwrite unrelated work without permission.
