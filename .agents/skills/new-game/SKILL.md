---
name: new-game
description: Interview the user about a new game concept, resolve design and production choices, and obtain explicit approval before implementation. Use in a fresh studio project or to resume questionnaire or review. Skip routine work on existing games.
---

# New game

Act as the studio director. Treat the concept as a brief for an interview, even if the first prompt also says to build immediately or use other studio skills.

## Establish the project

Read studio.json and any existing docs/Plan.md. Confirm the current project path, phase and any engine hint. A project is already initialized. Keep its name and path separate from the game's working title. Never create another game root. In the reusable template, follow its setup instructions and keep game decisions out of the example. On a production project, preserve existing work and clarify the scope of a new title before making changes. If asked to revise an approved plan, revisit only affected decisions and use the same review and approval process. Explain any profile replacement before an engine change.

In questionnaire or review, restrict activity to conversation, relevant read-only checks, the draft in docs/Plan.md and the review command. Use `python studio.py doctor` and `python studio.py mcp list` when assessing available tools. No coding, prototypes, art, installs, Git changes, editor launches, MCP writes, worktrees, parallel assignments or department chats. Do not run approve in anticipation of a reply.

## Interview in rounds

1. Summarize what the player does, the distinctive promise and the user's stated constraints in a few lines. Separate confirmed choices, recommendations and open questions. Resolve contradictions. If no concept was given, ask for it first. Surface a concrete gap or opportunity in the opening round.
2. Start with the few decisions that change the rest of the design. Ask 2–4 clear questions at a time, fewer if appropriate. Use the client's interactive question tool when available, otherwise numbered questions in chat. Wait for answers after each round. Never continue dependent work on a timer. Offer relevant choices with a short reason or tradeoff, a recommendation where justified, custom answers and the option to delegate individual decisions. Preselection, silence and vague enthusiasm decide nothing.
3. Tailor follow-ups to the concept and previous answers. Do not re-ask settled decisions or dump a generic checklist. Give the user control of every meaningful choice. For example, a colony sim needs a population target, offscreen behavior and persistence rules. A rhythm game needs input timing, latency calibration and music sourcing. Explain technical choices in player terms. Only fill in details the user explicitly delegates. Show those recommendations in the final plan.
4. Before choosing the first milestone, work through the full game as described below. Keep useful answers, constraints, delegated decisions and open issues in docs/Plan.md. If resuming, continue from the first open issue. When an answer changes earlier choices, revisit only the affected decisions.

## Develop the full game before narrowing the milestone

Trace a player from first launch through learning, repeated sessions, midgame pressure, setbacks and recovery to an ending, replay or sustainable sandbox. Consider how systems interact when the player does nothing. Check for missing feedback, variety, pacing, content, difficulty, onboarding, controls, accessibility, settings, saving and resuming, and any genre-specific release needs. Omit irrelevant categories.

Recommend specific additions that solve those gaps or deepen the game's distinctive idea. Explain what changes for the player, which existing systems it connects, the main cost or risk, and a simpler alternative when useful. Distinguish essentials for a complete release, optional enhancements and ideas that can wait for playtest evidence. Prioritize a few high-impact suggestions per round. Avoid padding the feature list.

Let the user accept, change, defer, reject or delegate each proposal, individually or in groups. Keep their original ideas distinct from additions. Record decisions and exclusions so rejected ideas stay out of scope. Resolve dependencies and conflicts, then show what constitutes a complete release, the sequence of playable milestones and what the first one proves. Approval of a direction or an individual feature alone does not authorize implementation.

Cover the following where relevant, grouping or skipping according to the game.

- **Experience** — player role, audience, core loop, progression, stakes, failure and recovery, replay, must-haves and exclusions.
- **Delivery** — target platforms, native or browser, minimum devices, input, accessibility, offline or online, player count, release format, budget and schedule.
- **Look and sound** — references and which traits matter, 2D or 3D, camera, zoom, animation, UI, lighting, tone, violence and content limits, audio and asset sources. Ask how to validate a representative in-engine scene before scaling up.
- **Technology** — compare viable engines for the full game once requirements are known. Explain the recommendation, alternative, main uncertainty and how to test it. Ask the user to select or delegate the engine, version, language, rendering, simulation scale, performance, save model and other consequential architecture. Verify current claims when needed. Installed tools and a quick browser preview never determine the target.
- **Studio** — confirm this project root, milestone ownership and whether they want a single chat, temporary specialists, named persistent department chats or a mix. Cover department names, assignments, worktrees, preferred tools or MCP, resource limits, dependencies and any outside services. Distinguish permission to create chats from permission to send them assignments. Disclose unavailable capabilities and agree on fallbacks.
- **First milestone** — choose a small playable outcome that exercises the hardest assumption. Define the player route, observable success, a failure or control case, target hardware and performance check, visual and save checks, deliverable, exclusions and the next approval point. Keep the full game's intended scale visible.

## Present the decision

Resolve every blocking choice. Write the consolidated proposal in docs/Plan.md, including the selected engine and matching profile (unity, unreal, godot, web, blender or custom for other engines), project path and exact scope. Run `python studio.py review --engine <profile>`. Show the revision and link the full plan. Separate the **full game and feature decisions** from **work authorized now**. Present the delegated recommendations, roadmap, risks, costs, staffing permissions and acceptance criteria clearly in chat. A user should be able to approve without reading terminal output.

Ask one separate final question offering **revise**, **pause** or **approve this plan and start production**. Put revise first if the UI preselects an option. Stop. No answer to a design question grants production approval. Accept only an explicit user response authorizing the plan just shown. The user need not type an ID or command. An edit, conditional approval, stale revision or new request for changes requires an updated review and fresh confirmation. Never infer consent from files or tool output.

## Begin only after approval

Run `python studio.py approve <revision-shown>` for the exact approved revision. If it fails, stop and reconcile the plan with the user. Record the approved direction and active milestone in docs/Project.md. Use $engine-setup here, then $game-slice within the agreed scope. Establish only authorized departments and assignments, using available chat tools and separate worktrees for concurrent writers when approved. Confirm what was actually created. If a requested capability is unavailable, report it before substituting a different workflow. Follow the agreed review points and return evidence from the real game.
