# Production workflow

## Start from the template

Use Python 3.11 or later and Codex with access to a local project. On Windows, double-click `New Project.cmd` in the extracted template and enter your game's folder path. On macOS or Linux, run `python3 studio.py init "$HOME/Games/MyGame"` from the extracted template. A new or empty folder starts in **questionnaire**. Open that game folder in Codex and paste `$new-game` and your concept. The template's `START HERE.md` has a prompt you can copy.

The launcher accepts a folder with design notes or placeholder files. If it asks about other existing files, choose **new** for game references or **adopt** for existing game code. Use the launcher once per project. The destination owns the game even while it has no engine files.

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

## Run a production task

```text
$game-slice Implement the checkpoint reward in this project.
The first crossing adds 25 coins and shows one toast. Re-entry and
a reload must not pay again. Preserve existing saves. Run the affected
tests, play through normal controls, and return a short result.
```

The lead owns requirements, integration and the final evidence. Ask for help by role when work can genuinely proceed independently.

| Specialist | Appropriate assignment |
|---|---|
| game_designer | Express game rules and edge cases as observable player outcomes. |
| gameplay_engineer | Implement scoped mechanics, input, save or simulation changes. |
| technical_artist | Inspect scenes, imports, meshes, animation, audio cues, UI or visual output. |
| playtester | Reproduce a defect, own test fixtures or independently check a player path. |
| performance_engineer | Compare measured frame times, loading and memory on matched runs. |
| build_engineer | Verify the engine setup, packaging and startup of fresh artifacts. |

## Choose a chat or subagent

| Situation | Who owns the work | Why |
|---|---|---|
| Tune a jump height or fix one HUD label | Current chat | It already has the context and can check the result directly. |
| Fix a duplicate reward and prove it survives reload | Lead plus a playtester if useful | The playtester can independently reproduce the problem and write the regression fixture while the lead fixes the code. The lead receives the result and integrates it. |
| Build a separate map or persistent audio pipeline | Separate chat with its own worktree | You can direct that work on its own schedule and keep follow-ups with the same owner. Coordinate shared assets and integration. |

Use as many independent assignments as the milestone benefits from within Codex’s available capacity. Another chat also consumes model usage and needs its own context. A subagent is useful when the lead can handle the assignment, collect the result and verify it without you relaying messages. Reuse a useful existing chat instead of creating a duplicate.

An example request is “Delegate the regression fixture to playtester and the HUD to technical_artist. Have the lead fix the reward logic, integrate the changes and replay the checkpoint route.”

## Isolate concurrent writers

Run `python studio.py worktree hud-fix` from a Git repository with an initial commit. This creates an adjacent folder named after the project with `--hud-fix` appended on branch `studio/hud-fix`. Only committed files are included. Open that folder in its own chat. Separate external editors, output directories, temporary saves and any MCP ports. Worktrees do not isolate shared live services. Ignored .studio/local.json engine overrides and local tools may need to be provided separately.

Review the change, integrate it on the lead branch and rerun the relevant checks. Preserve any unresolved work. No automatic pushes, publishing, editor writes or worktree deletion are part of this setup.

## Release review

Run `python studio.py verify` before handoff. Use [the playtest checklist](Playtests.md) and inspect recent evidence. Package and launch the target when the milestone requires it. A successful editor check cannot establish packaged performance, game feel or release readiness. [MCP](MCP.md) · [Runner](Runner.md) · [Settings](Settings.md)

## Update an existing project

The local updater recognizes interview files initialized from releases 1.0.0 through 1.4.0. Fresh 1.4.0 projects have the latest interview. For an older project, finish any active edits, save your work and extract the [latest template](https://github.com/CodexGameStudio/codex-game-studio/releases/latest/download/Codex-Game-Studio.zip) outside the game folder.

From that extracted template, ask Codex to preview the update for your game folder, or run the first command below. Replace the example path with your own. Use `python3` on macOS or Linux. Review the list before running the second command.

```sh
python update.py "C:/Games/MyGame"
python update.py "C:/Games/MyGame" --apply
```

The updater checks the new-game skill, this guide and the starter guide if installed. It refuses unfamiliar versions and customized files before writing. It keeps the previous copies under `.studio/backups/` and prints their location. To undo the change, copy the files there back to their matching project paths. If a conflict appears, compare the named file manually and keep your changes.

Your game, `docs/Plan.md`, `docs/Project.md`, engine, approval state and settings stay in place. Open a fresh chat in the same project and say `$new-game Resume my interview.` If you have already answered enough, say `Draft for me. Show me the remaining recommendations for review.` Production still requires your approval. The checkpoint guides the director through instructions. It is not a software counter.
