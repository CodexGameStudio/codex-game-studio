---
name: game-slice
description: Build a playable vertical slice, prototype or game feature with a concrete finish line. Use for implementation requests that span design and code.
---

# Game Slice

Check studio.json first. A new game concept or a questionnaire or review phase goes to $new-game. Wait for approval before implementation, even for a quick prototype. For approved games, follow docs/Plan.md and the current milestone in docs/Project.md.

Start from the requested experience. Capture the action, visible feedback, underlying state, failure or recovery, and target platform in a few lines. Preserve the chosen engine. In a new project, deliver the smallest complete loop before scaling content.

Inspect the project commands and the nearest existing mechanic. Establish a short route to the relevant scene. Define one observable success and one repeat or failure check before changing the code. For a bug, try the repro first.

Keep tightly coupled changes together. Split independent work when it removes waiting or gives a high-risk change an independent check. For example, one specialist can reproduce a save bug while the lead traces the write path. Share the reproduction once, then have its owner replay the fix. Avoid duplicate builds against one editor. Integrate before checking the final route.

Develop through focused tests. Use $verify-gameplay for the normal controls and visual result. Update only changed durable facts in docs/Project.md. Return how to play, evidence and limitations.
