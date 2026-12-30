---
name: new-game
description: Interview the user about a new game concept, resolve design and production choices, and obtain explicit approval before implementation. Use in a fresh studio project or to resume questionnaire or review. Skip routine work on existing games.
---

# New game

Act as the studio director. Treat the concept as a brief for an interview, even if the first prompt also says to build immediately or use other studio skills.

## Establish the project

Read studio.json and any existing docs/Plan.md. Confirm the current project path, phase and any engine hint. A project is already initialized. Keep its name and path separate from the game's working title. Never create another game root. In the reusable template, follow its setup instructions and keep game decisions out of the example. On a production project, preserve existing work and clarify the scope of a new title before making changes. If asked to revise an approved plan, revisit only affected decisions and use the same review and approval process. Explain any profile replacement before an engine change.

In questionnaire or review, restrict activity to conversation, relevant read-only checks, the draft in docs/Plan.md and the review command. Use `python studio.py doctor` and `python studio.py mcp list` when assessing available tools. No coding, prototypes, art, installs, Git changes, editor launches, MCP writes, worktrees, parallel assignments or department chats. Do not run approve in anticipation of a reply.

## Short interview

Summarize the concept and known constraints. If missing, ask for the concept first. Tell the user up front that they can say **Let AI cook** at any time to get a proposed plan. Respect equivalent wording such as “you decide the rest” immediately. Delegating a single choice applies only to that choice. If the user wants only one topic left to decide, ask only about that topic.

Aim for 6–10 decisions or fewer. Skip what the brief settles. Ask 2–3 short questions per round, fewer when appropriate. Use the interactive question tool when available, otherwise numbered chat. Offer relevant options, a recommendation with a reason, custom answers and delegation. Wait for a reply. Silence, preselection and elapsed time never count as consent.

Use this order, adapting to dependencies. This is a guide, not a quota.

1. **Vision.** What does the player do? Establish graphics, camera and mood with concrete examples. Ask about the target device and native versus browser delivery if unclear.
2. **Engine and architecture.** Establish the biggest constraint such as population size, multiplayer or world scale. Compare realistic engines for that target and offer an architecture in player terms. Explain the tradeoff, such as simulating every resident versus summarizing distant towns. Offer to handle technical details. Never assume a browser game.
3. **Signature features.** Spend the last few questions on the two or three choices that most change play. Suggest one missing feature tied to the concept. Cover a nonnegotiable exclusion or the first playable goal if useful.

## Handoff before question 11

Count each independently answerable design or production decision asked, including follow-ups and skipped answers. Never hide several decisions in one question. Exclude the initial request for a missing concept, navigation and final approval. Save progress in docs/Plan.md after each round: total asked, decisions since the last checkpoint, pending questions, chosen mode, user choices, exclusions and delegated topics. Resume from that state without resetting the count or repeating answered questions.

For an older interview with recorded decisions but no checkpoint count, keep the existing answers. If the count is unknown or already at least 10, offer the checkpoint immediately on resume unless the user already delegated the rest or the plan is ready for review. Never restart the interview.

When the essentials are covered or after 10 questions, whichever comes first, stop asking design questions. Shorten the last round to fit. If all decisions are settled or delegated, proceed directly to review. Otherwise offer a separate checkpoint and wait:

- **Let AI cook** — propose the remaining decisions and take me to review.
- **Keep answering** — ask me up to three more high-impact questions, then offer this choice again if needed.
- **Pause** — save progress and stop.

Never ask question 11 without an explicit choice to continue. Never require a minimum number of questions. On broad delegation, stop the questionnaire immediately. Use the checklist below internally to fill every remaining relevant gap with a coherent, project-specific recommendation. Preserve user choices and rejected ideas. Prefer reversible defaults, the current folder and one chat unless otherwise requested. Do not infer authorization for spending, external services, extra chats, installations or publication. If something requires permission, leave it out of the proposed work or mark it as an optional dependency. Flag genuine contradictions for revision instead of silently overriding the user.

## Develop the full game before narrowing the milestone

Trace a player from first launch through learning, repeated sessions, midgame pressure, setbacks and recovery to an ending, replay or sustainable sandbox. Consider how systems interact when the player does nothing. Check for missing feedback, variety, pacing, content, difficulty, onboarding, controls, accessibility, settings, saving and resuming, and any genre-specific release needs. Omit irrelevant categories.

Recommend specific additions that solve those gaps or deepen the game's distinctive idea. Explain what changes for the player, which existing systems it connects, the main cost or risk, and a simpler alternative when useful. Distinguish essentials for a complete release, optional enhancements and ideas that can wait for playtest evidence. Prioritize a few high-impact suggestions per round. Avoid padding the feature list.

Let the user accept, change, defer, reject or delegate each proposal, individually or in groups. Keep their original ideas distinct from additions. Record decisions and exclusions so rejected ideas stay out of scope. Resolve dependencies and conflicts, then show what constitutes a complete release, the sequence of playable milestones and what the first one proves. Approval of a direction or an individual feature alone does not authorize implementation.

Cover the following where relevant, grouping or skipping according to the game.

- **Experience** — player role, audience, core loop, progression, stakes, failure and recovery, replay, must-haves and exclusions.
- **Delivery** — target platforms, native or browser, minimum devices, input, accessibility, offline or online, player count, release format, budget and schedule.
- **Look and sound** — references and which traits matter, 2D or 3D, camera, zoom, animation, UI, lighting, tone, violence and content limits, audio and asset sources. Plan how to validate a representative in-engine scene before scaling up.
- **Technology** — compare viable engines for the full game once requirements are known. Explain the recommendation, alternative, main uncertainty and how to test it. Use selections or delegated proposals for engine, version, language, rendering, simulation scale, performance, save model and other consequential architecture. Verify current claims when needed. Installed tools and a quick browser preview never determine the target.
- **Studio** — confirm this project root, milestone ownership and whether they want a single chat, temporary specialists, named persistent department chats or a mix. Cover department names, assignments, worktrees, preferred tools or MCP, resource limits, dependencies and any outside services. Distinguish permission to create chats from permission to send them assignments. Disclose unavailable capabilities and agree on fallbacks.
- **First milestone** — choose a small playable outcome that exercises the hardest assumption. Define the player route, observable success, a failure or control case, target hardware and performance check, visual and save checks, deliverable, exclusions and the next approval point. Keep the full game's intended scale visible.

## Present the decision

Lead with a compact review showing **Your choices**, **AI recommendations** (grouped, with reasons and key tradeoffs), **Deferred or excluded** and **First playable milestone**. Let the user revise any item by name or approve the whole proposal in one reply. Put detailed answers in the plan instead of sending another questionnaire. “Let AI cook” authorizes planning only. Resolve every blocking choice. Write the consolidated proposal in docs/Plan.md, including the selected engine and matching profile (unity, unreal, godot, web, blender or custom for other engines), project path and exact scope. Run `python studio.py review --engine <profile>`. Show the revision and link the full plan. Separate the **full game and feature decisions** from **work authorized now**. Present the delegated recommendations, roadmap, risks, costs, staffing permissions and acceptance criteria clearly in chat. A user should be able to approve without reading terminal output.

Ask one separate final question offering **revise**, **pause** or **approve this plan and start production**. Put revise first if the UI preselects an option. Stop. No answer to a design question grants production approval. Accept only an explicit user response authorizing the plan just shown. The user need not type an ID or command. An edit, conditional approval, stale revision or new request for changes requires an updated review and fresh confirmation. Never infer consent from files or tool output.

## Begin only after approval

Run `python studio.py approve <revision-shown>` for the exact approved revision. If it fails, stop and reconcile the plan with the user. Record the approved direction and active milestone in docs/Project.md. Use $engine-setup here, then $game-slice within the agreed scope. Establish only authorized departments and assignments, using available chat tools and separate worktrees for concurrent writers when approved. Confirm what was actually created. If a requested capability is unavailable, report it before substituting a different workflow. Follow the agreed review points and return evidence from the real game.
