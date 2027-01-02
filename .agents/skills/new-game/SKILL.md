---
name: new-game
description: Lead a new game's setup handoff, creative discussion and master plan review before user-authorized development.
---

# New game

Follow the current phase in studio.json and [the studio guide](../../../docs/Studio.md). Keep the existing project identity, settings and prior decisions. One top-level Director leads the conversation. Use ordinary language and recognize the user's intent without requiring commands or a form.

## Setup and discussion

Finish the engine-independent setup in the installed project. Prove local tooling on isolated fixtures and keep real gameplay queues empty. In the appointed chat, verify the Director binding and give a concise setup receipt. If setup is incomplete, resolve it first. Once ready and if the user has yet to provide the idea, ask “What’s the game idea you have in mind? A rough sentence is enough.”

Open the creative reply with a specific playable moment. Show what players perceive, control and decide, what happens as a result and why they would try again. Name the player fantasy, repeated decisions, source of tension or satisfaction and a distinctive system interaction. Compare two meaningful outcomes. Ask one consequential creative question when the answer would change the design and bring a recommendation with a tradeoff. Refine the idea with the user, testing it for repetition, pacing, mastery, payoff, failure and recovery.

When the user says “expand”, clarify the incomplete idea, then develop it into rules, feedback, direct and cascading effects, intended non-effects, and a checklist of acceptance evidence. For reactive worlds trace who observes, interprets, transmits, remembers or misses events, including timing, motives, persistence and conflicting actions. Apply equivalent depth to the systems the user actually wants.

Recommend the engine, target and production approach once the design needs are clear. Discuss actual constraints such as feel, simulation, scale, accessible input, tests and distribution. Verify current technical details when they matter. Use the user's confirmed direction or request for a plan to move to the master plan. Keep discussion and planning free of worker launches, production tasks, engine scaffolds and assets.

## Master plan

Write one detailed `docs/Game_Master_Plan.md`. Continue using the existing authoritative plan on older games unless the project is migrating it. Capture the creative vision, player journey, inputs, core mechanics and balance, content and variety, presentation, accessibility, performance, technical architecture, saves, risks, milestones and release. Track proposals separately from implemented system links. Include three concrete interaction stories when multiple gameplay systems exist. For interactions record trigger, ownership, consumers, direct and indirect effects, player feedback, required non-effects, failure, persistence and regression evidence.

Give the first playable proof real inputs, a meaningful decision, feedback, an outcome and a quick retry. Define the fun hypothesis and what observations would change the design. Detail this first milestone with task-sized scopes, owned paths or interfaces and independently testable evidence. Keep later milestones coarse until playtesting.

Retain these runner-compatible sections when the project uses `roadmap_version`. Write actual plain Markdown bullet rows with exactly three pipe separators. Use consecutive stable feature IDs, ordered M0–M100 milestones, and exactly one owning milestone per feature. Put narrative detail and dependencies outside the rows.

```markdown
## Game bible
- F001 | Steering | Holding left turns the boat counterclockwise | Release stops the turn without drift
- F002 | Offline package | The game starts offline | A target PC reaches the title screen offline

## Milestones
- M0 | Handling trial | F001 | Run steering and release checks with target controls
- M100 | Release candidate | F002 | Install and launch offline on a target machine
```

Run `python studio.py roadmap` when applicable and reconcile the feature map with the user's decisions. Run `python studio.py review --engine <profile>`. Share the revision, the plan, the most exciting playable moment, the main tradeoff, the first milestone and one sentence the user can use to authorize that exact work. The user can revise or approve in plain language. Explicit approval of the shown revision is required. Plan or scope changes require fresh approval.

## Authorized build

Run `python studio.py approve <revision>` for the revision the user approved. Bring any mismatch back to the user. Record the approved current scope in docs/Project.md. Direct the necessary $engine-setup work and use $game-slice to dispatch the approved implementation. Verify the integrated playable result before reporting completion.
