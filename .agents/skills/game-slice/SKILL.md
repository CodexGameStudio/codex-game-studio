---
name: game-slice
description: Lead or implement approved playable work with focused delegation, cross-system analysis and player evidence.
---

# Game Slice

Check studio.json and current approved scope. Route an undeveloped concept or a plan under review to $new-game. For an authorized build, read docs/Project.md and the relevant part of the master plan. Use `python studio.py roadmap <milestone>` where configured. Keep the scope and engine the user approved.

Write the intended player action, decision, feedback, visible result, recovery and reason to repeat. Define the runtime normal path and the failure or replay case. For a bug, establish the reproduction. For a design hypothesis, name the signal that would cause a revision. Map direct and downstream dependencies, intentional non-effects and cascading checks before editing. Refresh the map as implementation exposes new links or the integration baseline moves.

The Director dispatches every executable task. Give ready work to native workers in parallel where scope and resources allow. Assign using Beads and `python tools/flow.py assign` so the worker starts with an owner, baseline, paths and isolated checkout. Hand the worker only the task and acceptance evidence. Read [Director and workers](../../../docs/Director.md) for the operating contract.

If assigned as a worker, develop in the assigned checkout, stay within the owned paths, exercise the actual relevant behavior, and submit through the workflow. Surface dependency or scope changes to the Director. With integration responsibilities, rely on the configured cascade for affected checks, and have a separate verification owner exercise the combined runtime route. Use $verify-gameplay for behavior and $verify-milestone for handoff.

Record durable changes in docs/Project.md and return controls, player evidence and important remaining risks.
