# Production workflow

## Start from the template

Install Python 3.11 or later and use Codex with local project access. Follow the [launcher guide](Launcher.md) or create a project from the command line below. Keep the template separate from the game folder. A new or empty folder starts in **questionnaire**. The new project's main chat owns the interview and production.

The equivalent PowerShell commands below start a blank game, add the interview to a folder of references, or copy the playable demo. Choose one.

```powershell
python studio.py init "C:\Games\MyGame" --engine auto
python studio.py init "C:\Games\MyConcept" --new-game
python studio.py init "C:\Games\Practice" --engine demo
```

An engine argument on a blank game is a preference for the interview. The installer supplies studio tools. It leaves the game, editor, license and test cases to the approved setup. Existing games can use auto detection or an explicit profile.

The demo is a standalone browser game. Regular profiles contain the studio tools and leave game content to your project. With Git installed, the installer initializes a repository for your game folder. Commit a working baseline before splitting work.

## From concept to approval

The director runs the commands. You answer the questions and decide when to begin.

You can say **“Draft for me”** at any point. Codex will recommend answers for the remaining decisions and show them separately from your choices. By question 10 you can hand over the rest, continue in rounds of up to three, or pause. You still approve the plan before production.

Choose **Help me choose** when you want an engine recommendation. Tell the director where you want people to play the finished game, such as through a web link, an installed PC game distributed through Steam, or a mobile app. Mention when the first demo has a different target. The director compares practical engines after gathering the requirements and explains tradeoffs and the first test of the recommendation. If you delegate the decision before settling the target, the director flags the release assumption for review.

Before implementation, the director walks through the full player experience, identifies missing systems and proposes features specific to your concept. You can accept, change, defer, reject or delegate each choice. The roadmap describes the complete intended game. You decide how much of it to authorize now. Playtests can expose further gaps, which the director brings back for review.

| Phase | Your decisions | What the director can do |
|---|---|---|
| Questionnaire | Decide or delegate meaningful choices in small rounds. | Read the concept, inspect tools and keep answers and open questions in `docs/Plan.md`. |
| Review | Read the proposal, ask for changes, pause or explicitly authorize production. | Run `python studio.py review --engine <profile>` and present the revision, choices, risks, team and acceptance checks. |
| Production | Work begins within the approved scope. | Record your explicit decision with `python studio.py approve <revision>`, update the game brief, create the actual game here, connect tools and verify the milestone. |

If you leave during planning, open the same project and ask `$new-game Resume my interview.` An answer to a questionnaire item never approves the plan. Editing the proposal, changing the selected profile or moving the folder before approval requires a fresh review. The user can approve in plain language.

During planning, you can inspect tools and prerequisites. The runner, profile changes, MCP configuration and worktree commands require an approved revision. Review tool and file permissions separately in Codex.

To revisit an approved production plan, tell the director what to change. A new review pauses the studio again. Approval with the same engine keeps current test commands. Approving a different engine backs up the old profile, then generates a new one. Engine migration and custom test updates require separate implementation.

## Adopt an existing game

Use a separate destination outside the template. Existing game files are left in place. The installer preflights collisions, adds local artifact exclusions to .gitignore, and normally refuses to replace any existing workflow file. If only AGENTS.md conflicts, review its instructions before adding `--merge-instructions`. This appends the studio section. If your game already has .codex/config.toml or overlapping tooling, create a separate temporary reference installation and have Codex merge nonconflicting sections after reviewing both versions. Keep one TOML table per server.

Open the new project root in Codex. Fill in [the game brief](Project.md) or link the existing design source. Run `python studio.py doctor` and address only the dependencies for this game. Set up the test routes in [Engines.md](Engines.md) and review [studio.json](../studio.json). Changing engines in place with `python studio.py configure --engine auto` saves the prior profile in .studio/backups. Use this only for an intentional profile change. The demo itself uses custom commands, so do not reconfigure it for ordinary use.

## Approval to first playtest

Keep the approved full game bible in `docs/Plan.md`. Give each approved feature one owning milestone. Number meaningful checkpoints along M0–M100, leaving gaps for later refinements. M25, for example, names a checkpoint and implies no percentage of work completed. Use the active ID in `docs/Project.md` and read one chunk with `python studio.py roadmap M25` before working. Older projects can read the corresponding plan section directly.

### How the roadmap works

Start with a short description of what the player does, then detail the features, visuals, systems, scope and exclusions in the same document. Each release requirement has an ID, observable behavior and acceptance check. Each checkpoint has one or more IDs and an exit test. Here is an example of the required rows.

```text
## Game bible
- F001 | Helm | Left turns the boat | Release stops the turn
- F002 | Camera | Top-down pixel art keeps the pier visible | Inspect the approach at the target resolution
- F003 | Rescue | A rescued sailor boards the boat | Return the sailor to the pier
- F004 | Release | The packaged game runs offline | Launch on a clean target computer

## Milestones
- M0 | Handling and framing | F001, F002 | Navigate the channel and inspect the pier
- M25 | Rescue loop | F003 | Complete a rescue and retry a failed trip
- M100 | Release candidate | F004 | Install, launch and repeat the complete player route
```

For new projects, `python studio.py roadmap` checks the rows. Review and approval also check the same structure. Unmapped features, unknown IDs and duplicate assignments block review. This verifies the declared mapping only. The director must still compare the bible to your brief, check dependencies and run the actual tests. A later regression test can revisit any feature without adding a second owner.

The design draws on [Unity’s scope guidance](https://unity.com/blog/one-page-game-design-document) and [bidirectional requirements traceability](https://swehb.nasa.gov/spaces/SWEHBVD/pages/102695427/SWE-052%2B-%2BBidirectional%2BTraceability). The checkpoint scale and one-owner rule are conventions of this template.

The director checks the current objective, handles tiny changes and resolves blocking decisions. Use one Codex project. Once staffing is approved, persistent department chats keep recurring ownership and context. Open temporary worker chats for distinct assignments when independent work can finish sooner or cover a meaningful risk. Reuse active owners. Department and worker chats never delegate. Only the director coordinates and can use subagents after explicit user opt-in. The workflow adds no concurrency cap and preserves your model and speed choices. [Codex worktrees](https://learn.chatgpt.com/docs/environments/git-worktrees) · [Codex subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)

### Assign one outcome

```text
M25 · Checkpoint reward
Own reward logic and its fixture. Keep the save schema and HUD
interface unchanged. First crossing adds 25 coins and shows one
toast. Re-entry and reload must not pay again. Run the focused
test. Return the change, command, result and any gap.
```

Reference the milestone, existing contracts and project brief. List the ownership boundary, acceptance checks and stopping point. In the lead checkout use `python studio.py tasks` and claim the task before assigning to avoid duplicate owners. Release the claim after integration, verification or cancellation. Keep related changes with one owner and reserve separate review for meaningful risks.

| Role | Typical ownership |
|---|---|
| Game design | Player rules, feedback and edge cases. |
| Gameplay engineering | Mechanics, input, saves and simulation. |
| Technical art | Scenes, imports, meshes, animation, audio cues, UI and visual checks. |
| QA | Reproduce defects, maintain fixtures and run the assigned playtest stage. |
| Performance engineering | Measure frame time, loading and memory on matched runs. |
| Build engineering | Own setup and packaging and run the assigned build stage. |

## Isolate concurrent writers

Run `python studio.py worktree hud-fix` from a Git repository with an initial commit. This creates an adjacent folder named after the project with `--hud-fix` appended on branch `studio/hud-fix`. Only committed files are included. Open that folder in its own chat. Separate external editors, output directories, temporary saves and any MCP ports. Worktrees do not isolate shared live services. Ignored .studio/local.json engine overrides and local tools may need to be provided separately.

Have owners run focused checks, then integrate on the lead branch. Keep separate editor instances where possible and designate one writer for a shared live editor, scene or binary asset. Preserve any unresolved work. No automatic pushes, publishing, editor writes or worktree deletion are part of this setup.

## Release review

Run one relevant check or build per integrated stage. Use `python studio.py verify --require-playtest` at playable handoff, then inspect the [playtest evidence](Playtests.md). Package and launch the target when required. The assigned QA or build owner can execute the stage. The director validates that the revision, artifact, environment and acceptance criteria match, then reruns only missing or affected checks. Record what was actually observed and any gaps. A successful editor check cannot establish packaged performance, game feel or release readiness. [MCP](MCP.md) · [Runner](Runner.md) · [Settings](Settings.md)

## Update an existing project

The local updater recognizes interview files initialized from previous template releases. Fresh projects include the current production workflow. For an older project, finish any active edits, save your work and extract the [latest template](https://github.com/CodexGameStudio/codex-game-studio/releases/latest/download/Codex-Game-Studio.zip) outside the game folder.

From that extracted template, ask Codex to preview the update for your game folder, or run the first command below. Replace the example path with your own. Use `python3` on macOS or Linux. Review the list before running the second command.

```sh
python update.py "C:/Games/MyGame"
python update.py "C:/Games/MyGame" --apply
```

The updater checks the new-game skill, this guide and the starter guide if installed. It refuses unfamiliar versions and customized files before writing. It keeps the previous copies under `.studio/backups/` and prints their location. To undo the change, copy the files there back to their matching project paths. If a conflict appears, compare the named file manually and keep your changes.

Your game, `docs/Plan.md`, `docs/Project.md`, engine, approval state and settings stay in place. Open a fresh chat in the same project and say `$new-game Resume my interview.` If you have already answered enough, say `Draft for me. Show me the remaining recommendations for review.` Production still requires your approval. The checkpoint guides the director through instructions. It is not a software counter.
