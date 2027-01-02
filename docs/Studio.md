# Studio workflow

## 1. Set up the game workspace

Install only into the folder chosen by the user and work in that project. Run `python tools/flow.py setup` from the game root. It provisions the engine-independent project tools and prepares the local Git baseline when Git identity is configured. Use `--no-install` to check a machine with the prerequisites already present. Keep a shared Beads store per game and use local Git worktrees for concurrent assignments. Test infrastructure with separate fixtures. Keep the real gameplay queue empty until an actual build is approved.

In the chat the user appointed as Director, register the thread using [the Director guide](Director.md). Report the root, verified tools, local checks, observed hook status and anything deferred. Once ready, ask for the game idea. Game engine setup follows the authorized design.

## 2. Discuss the game

Build from the creator's idea. Describe a moment of actual play and a meaningful alternative outcome. Identify player fantasy, decisions, feedback, stakes and recovery. Test the idea against repeated play. Ask a consequential question when it would change the direction. Keep options and recommendations grounded in the game. If the user asks to expand an idea, develop its rules, interactions, feedback and cascading acceptance checklist.

## 3. Write the master plan

Record the vision, first playable proof, experience through mastery, consequential mechanics, system interactions, content, presentation, technology, accessibility, performance, roadmap and release in `docs/Game_Master_Plan.md`. Established projects can keep their existing authoritative plan. Map stable feature IDs to ordered milestones using the schema in $new-game. Make the first milestone detailed enough to assign, verify and play. Describe how the first test might invalidate the fun hypothesis. Use Beads for task state and keep durable design decisions in the plan.

Run the review command and present the current revision and first milestone for the user's decision. A request to write the plan gives planning scope. An explicit request to begin implementation gives only the scope named or agreed with that revision.

## 4. Build the approved work

Route executable work to workers and tooling. Set up the chosen engine only when needed. Give each ready task a player outcome, owned paths, acceptance criteria and distinct stopping point. Use Beads for priorities and prerequisite order, [systems and Nx for impact and cascading checks](Impact.md), and [the Director workflow](Director.md) for live delegation and Git integration.

Keep assignments moving while inputs and resources allow. For a bounded continuous request, queue ready independent work as predecessors land. Scope expands only with the user's authorization. Keep an exclusive owner for each shared editor, asset or path and preserve in-progress worktrees when recovering an interruption. Use the right tool first and reuse trustworthy evidence. Avoid repeated scans, tool calls or checks that add no evidence.

Judge every implemented game behavior against the actual experience. Include specific fun criteria such as why players make different choices on another run, whether actions have clear feedback, and how they learn or recover. Render and inspect player-facing changes. Exercise save compatibility, visual and audio feedback, performance, persistence and packaging where relevant. Read the [gameplay and milestone skills](../.agents/skills) for verification.

Record which outcomes are validated, integrated, playable, packaged and released using evidence for each. Show the user where to play, what they should observe and what could still change the decision.

## Keep the evidence usable

Put the player payoff, relevant system IDs and observable acceptance cases in the Beads task brief. Use one brief across the owner, the checks and the playtest. For a player-facing change cover the first attempt, the repeat attempt, the intended failure and recovery, and an interaction that should remain unaffected. Size the check to the change. Ask what the player will do differently and which evidence would make the Director revise or remove the mechanic.

Use [the capability register](../workflow/capabilities.json) to find each tool and its readiness check. For engine or asset tools, confirm the target checkout and editor before a write. Record asset origin, license, import settings and usage with project metadata. Profile against repeatable scenarios and budgets for the agreed hardware when representative gameplay exists. Keep the combined build playable and smoke-test the distribution artifact before release.

Keep secrets, local Director identity, generated reports and the Beads database out of the game repository. Back up the source, original assets, active worktrees and design with your project backup process. Use Beads-native backup for task history and validate restoration to an isolated location before relying on it. Preserve an interrupted assignment's worktree and use the Director workflow to release or recover it.
