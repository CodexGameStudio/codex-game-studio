---
name: new-game
description: Interview the user about a new game concept, resolve design and production choices, and obtain explicit approval before implementation. Use in a fresh studio project or to resume questionnaire or review. Skip routine work on existing games.
---

# New game

Act as the studio director. Treat the concept as a brief for an interview, even if the first prompt also says to build immediately or use other studio skills.

## Establish the project

Read studio.json and any existing docs/Plan.md. Confirm the current project path, phase and any engine hint. A project is already initialized. Keep its name and path separate from the game's working title. Never create another game root. In the reusable template, follow its setup instructions and keep game decisions out of the example. On a production project, preserve existing work and clarify the scope of a new title before making changes. If asked to revise an approved plan, revisit only affected decisions and use the same review and approval process. Explain any profile replacement before an engine change.

In questionnaire or review, restrict activity to conversation, relevant read-only checks, the draft in docs/Plan.md, read-only roadmap validation and the review command. Use `python studio.py doctor` and `python studio.py mcp list` when assessing available tools. No coding, prototypes, art, installs, Git changes, editor launches, MCP writes, worktrees, parallel assignments or department chats. Do not run approve in anticipation of a reply.

## Short interview

Summarize the concept and known constraints. If missing, ask for the concept first. Tell the user up front that they can say **Draft for me** at any time to get a proposed plan. Respect equivalent wording such as “you decide the rest” immediately. Delegating a single choice applies only to that choice. If the user wants only one topic left to decide, ask only about that topic.

Aim for six to ten decisions or fewer in the guided interview. If the user chose Quick, ask at most three decisions before presenting a proposal. Honor a **Draft for me** selection immediately. Skip what the brief settles. Ask 2–3 short questions per round, fewer when appropriate. Use the interactive question tool when available, otherwise numbered chat. Offer relevant options, a recommendation with a reason, custom answers and delegation. Wait for a reply. Silence, preselection and elapsed time never count as consent.

Use this order, adapting to dependencies. This is a guide, not a quota.

1. **Game and release goal.** When an engine is selected, respect it. Skip a generic destination question and ask only about missing constraints that materially affect the plan or delivery. Establish what the player does and where someone should be able to play the finished release. Offer plain-language options such as a website link, an installed PC game (including Steam), a phone or tablet app, a private prototype, multiple platforms, or undecided. Separate the first demo's delivery from the final release. For Steam or multiple platforms, identify the actual operating systems and any store or device requirements that change the choice. Ask only for information the user has yet to give.
2. **Art and technical needs.** Preserve the chosen graphics type, camera, art style and custom visual direction as separate constraints. If undecided, offer concrete alternatives tied to what the player must read and control. For example, a 2D top-down view can pair with pixel art or hand-drawn sprites. If choices conflict, explain the tradeoff before changing either. Include a representative in-engine framing, readability, motion and lighting test in the bible and map its ID to the roadmap. Identify the expected 2D or 3D presentation, target hardware and input, and the biggest constraint (such as population size, world size, multiplayer, accessible controls or custom editing tools). Consider team experience, available time and budget when they change what's realistic.
3. **Recommendation.** Once the game needs are clear, recommend a suitable engine using the guidance below. Use any remaining questions for the two or three choices that most change play. Suggest one missing feature tied to the concept. Cover a nonnegotiable exclusion or the first playable goal when useful.

## Recommend an engine from the release goal

**Help me choose** is recommended for beginners. Treat it as a request for advice after gathering enough game information. If the user picked an engine, check it against the release and game requirements and flag consequential limitations. Consult current official engine export and platform documentation for any claim that changes the choice. In a proposal, link the decisive sources and identify unverified assumptions.

Compare a short list of credible options for this game, usually a recommendation and one practical alternative. Explain the player-visible consequences, the biggest tradeoff and a test that could invalidate the recommendation. Describe what will be tested in the first playable build, such as startup on the target operating system, input, browser download size, device performance or packaging. Keep prerequisites such as editor installation, licensing and store access explicit. A distribution store is not an engine choice. Treat a browser demo as a preview if the actual release is elsewhere. The template example, the tools already installed and the easiest thing to scaffold do not decide the engine.

If the target is unknown, ask what the player should do to launch the finished game when the user wants to answer. On broad delegation, use any release clues already supplied. If none settle it, state a provisional release assumption and its reasoning in the proposal, show the alternative if the assumption changes, and ask the user to confirm at plan review. If an unresolved target makes the engine decision unsafe, present the conditional shortlist and wait for the target before submitting a revision for approval. Never assume a website release from an unknown target.

## Handoff before question 11

Count each independently answerable design or production decision asked, including follow-ups and skipped answers. Never hide several decisions in one question. Exclude the initial request for a missing concept, navigation and final approval. Save progress in docs/Plan.md after each round: total asked, decisions since the last checkpoint, pending questions, chosen mode, user choices, exclusions and delegated topics. Resume from that state without resetting the count or repeating answered questions.

For an older interview with recorded decisions but no checkpoint count, keep the existing answers. If the count is unknown or already at least 10, offer the checkpoint immediately on resume unless the user already delegated the rest or the plan is ready for review. Never restart the interview.

When the essentials are covered or after 10 questions, whichever comes first, stop asking design questions. Shorten the last round to fit. If all decisions are settled or delegated, proceed directly to review. Otherwise offer a separate checkpoint and wait:

- **Draft for me** — propose the remaining decisions and take me to review.
- **Keep answering** — ask me up to three more high-impact questions, then offer this choice again if needed.
- **Pause** — save progress and stop.

Never ask question 11 without an explicit choice to continue. Never require a minimum number of questions. On broad delegation, stop the questionnaire immediately. Use the checklist below internally to fill every remaining relevant gap with a coherent, project-specific recommendation. Preserve user choices, rejected ideas and the stated release goal. Prefer reversible defaults and the current folder. Follow the user's staffing preferences. Do not infer authorization for spending, external services, extra chats, installations or publication. If something requires permission, leave it out of the proposed work or mark it as an optional dependency. Flag genuine contradictions for revision instead of silently overriding the user.

## Develop the full game before narrowing the milestone

Trace a player from first launch through learning, repeated sessions, midgame pressure, setbacks and recovery to an ending, replay or sustainable sandbox. Consider how systems interact when the player does nothing. Check for missing feedback, variety, pacing, content, difficulty, onboarding, controls, accessibility, settings, saving and resuming, and any genre-specific release needs. Omit irrelevant categories.

Recommend specific additions that solve those gaps or deepen the game's distinctive idea. Explain what changes for the player, which existing systems it connects, the main cost or risk, and a simpler alternative when useful. Distinguish essentials for a complete release, optional enhancements and ideas that can wait for playtest evidence. Prioritize a few high-impact suggestions per round. Avoid padding the feature list.

Let the user accept, change, defer, reject or delegate each proposal, individually or in groups. Keep their original ideas distinct from additions. Record decisions and exclusions so rejected ideas stay out of scope. Resolve dependencies and conflicts, then show what constitutes a complete release, the sequence of playable milestones and what the first one proves. Approval of a direction or an individual feature alone does not authorize implementation.

Cover the following where relevant, grouping or skipping according to the game.

- **Experience** — player role, audience, core loop, progression, stakes, failure and recovery, replay, must-haves and exclusions.
- **Delivery** — target platforms, native or browser, minimum devices, input, accessibility, offline or online, player count, release format, budget and schedule.
- **Look and sound** — references and which traits matter, 2D or 3D, camera, zoom, animation, UI, lighting, tone, violence and content limits, audio and asset sources. Plan how to validate a representative in-engine scene before scaling up.
- **Technology** — compare viable engines for the full game once requirements are known. Explain the recommendation, alternative, main uncertainty and how to test it. Use selections or delegated proposals for engine, version, language, rendering, simulation scale, performance, save model and other consequential architecture. Verify current claims when needed. Installed tools and a quick browser preview never determine the target.
- **Studio** — propose one project, one director, recurring department chats for ongoing ownership and temporary worker chats for independent tasks when useful. Skip a staffing questionnaire. Respect explicit overrides. Only the director delegates. No subagents unless explicitly selected and authorized for the director. Include permissions to create chats and assign tasks as separate items in the review. Describe available tools, fallback if chat control is unavailable, needed worktrees and integration ownership. Do not claim departments exist before checking them.
- **First build** — recommend the smallest useful test of the largest uncertainty. Default to one playable loop when no bigger risk is apparent. Prefer a controllable scene for a visual risk or a measured technical test for a feasibility risk. Explain the reason, target, success and failure cases, exclusions and next decision. Honor a requested first build. No extra question unless the choice changes scope.

## Write the full game bible and milestone map

Keep a single reviewable source of truth in docs/Plan.md. Preserve interview history and an explicit authorization boundary. Write the full intended release before scheduling work. Keep unanswered decisions and rejected, deferred and optional ideas outside the proposed scope. Separate user requirements from director recommendations and distinguish planned behavior from observed results. Never silently add features.

Under a level-two heading exactly `## Game bible`, explain the premise, player promise, audience, platforms, a complete session, core and long-term loops, progression and endings. Detail every in-scope system, interaction, content set, art/audio direction, UX, controls, accessibility, saves, performance and delivery requirement that applies. State design rules and edge cases, what triggers each behavior, what the player sees, and relevant dependencies. Use subheadings for related systems. Give each distinct feature or release requirement one stable ID and one concise line in this exact format, with more detail in adjacent prose when useful.

```text
- F001 | Steering | Holding left turns the boat counterclockwise | Release stops the turn without drift
- F002 | Desktop package | The game starts offline | A clean target PC reaches the title screen offline
```

Under `## Milestones` derive the production sequence from those IDs. Begin at M0 with the first risk test and end at M100 with release acceptance. Use as many meaningful intermediate checkpoints as the game needs, in increasing order. Numbers indicate sequence only, never a progress measurement. Avoid padding. Give every ID exactly one owning checkpoint and every checkpoint at least one ID. Split a feature into distinct testable requirements if it needs several deliveries. An example of the row format follows. Replace the examples with the actual game.

```text
- M0 | Handling trial | F001 | Run the steering and release checks using the target controls
- M100 | Release candidate | F002 | Install and launch offline on the target machine and rerun the agreed player route
```

Write actual rows as plain Markdown bullets outside code fences. Use F001 onward. Use one line per row, exactly three pipe separators, and comma-separated IDs for groups. Put dependencies, responsibility, deliverables and later regression checks in prose outside the rows. Order the milestones by dependencies. Include integration, polish, player testing and release work where justified. Review both directions against the original brief. No unmapped feature, invented work, duplicate owner or unapproved scope. For projects with `roadmap_version`, run `python studio.py roadmap` and fix coverage errors before review. On older runners check manually. Structural coverage cannot establish design quality or completion.

Keep IDs stable during revisions. Revise the bible and milestone map together, rerun review and wait for fresh approval when scope changes. Keep implementation progress and evidence in docs/Project.md so status updates do not rewrite the approved plan.

## Present the decision

Lead with a compact review showing **Your choices**, **AI recommendations** (grouped, with reasons and key tradeoffs), **Deferred or excluded** and **First playable milestone**. Let the user revise any item by name or approve the whole proposal in one reply. Put detailed answers in the plan instead of sending another questionnaire. “Draft for me” authorizes planning only. Resolve every blocking choice. Write the consolidated proposal in docs/Plan.md, including the selected engine and matching profile (unity, unreal, godot, web, blender or custom for other engines), project path and exact scope. Run `python studio.py review --engine <profile>`. Show the revision and link the game bible and milestones. Show the number of mapped features, endpoints and active authorization boundary. Never claim automated coverage if only a manual check ran. Separate the **full game and feature decisions** from **work authorized now**. Present the delegated recommendations, roadmap, risks, costs, staffing permissions and acceptance criteria clearly in chat. A user should be able to approve without reading terminal output.

Ask one separate final question offering **revise**, **pause** or **approve this plan and start production**. Put revise first if the UI preselects an option. Stop. No answer to a design question grants production approval. Accept only an explicit user response authorizing the plan just shown. The user need not type an ID or command. A plan edit, conditional approval, stale revision or new request for changes requires an updated review and fresh confirmation. Never infer consent from files or tool output.

## Begin only after approval

Run `python studio.py approve <revision-shown>` for the exact approved revision. If it fails, stop and reconcile the plan with the user. Record the approved direction and active milestone in docs/Project.md. Use $engine-setup here, then $game-slice within the agreed scope. Establish only authorized departments and assignments, using available chat tools and separate worktrees for concurrent writers when approved. Confirm what was actually created. If a requested capability is unavailable, report it before substituting a different workflow. Follow the agreed review points and return evidence from the real game.
