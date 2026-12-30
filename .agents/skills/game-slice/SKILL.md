---
name: game-slice
description: Build a playable vertical slice, prototype or game feature with a concrete finish line. Use for implementation requests that span design and code.
---

# Game Slice

Check studio.json first. A new game concept or a questionnaire or review phase goes to $new-game. Wait for approval before implementation, even for a quick prototype. For approved games, read the current milestone ID in docs/Project.md and use `python studio.py roadmap M25` with that ID to load its chunk of the approved game bible. Use the relevant part of docs/Plan.md directly in older projects without the command. Milestones use sparse M0–M100 checkpoints. Each approved feature has one owning milestone. Keep this slice inside the active milestone and bring scope changes back for approval.

Start from the requested experience. Capture the action, visible feedback, underlying state, failure or recovery, and target platform in a few lines. Preserve the chosen engine. In a new project, deliver the smallest complete loop before scaling content.

Inspect the project commands and the nearest existing mechanic. Establish a short route to the relevant scene. Define one observable success and one repeat or failure check before changing the code. For a bug, try the repro first.

The director handles tiny changes and work that blocks everyone else. Keep tightly coupled changes with one owner. Within approved staffing, assign recurring work to an existing department chat and distinct independent work to a temporary worker chat when it saves time or adds useful risk review. Department and worker chats execute their assignments directly. Only the director can use subagents after explicit user opt-in.

Give each owner the milestone ID, files or interfaces, acceptance checks and stopping point. Reference shared contracts and the game brief instead of copying the plan. Use separate worktrees for concurrent writers and one writer per editor or shared asset. Have the owner run the closest focused checks. Integrate before the final route, then use one integrated verification for the stage. If an assigned QA or build owner already ran it on the integrated revision, reuse the evidence and repeat only missing or affected checks.

Develop through focused tests. Use $verify-gameplay for the normal controls and visual result. Update only changed durable facts in docs/Project.md. Return how to play, evidence and limitations.
