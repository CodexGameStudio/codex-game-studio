<div align="center">

<img src="site/cover.png" width="100%" alt="Codex Game Studio. A lighthouse over the sunset sea.">

# Codex Game Studio

**Describe your game. Open a ready-to-review Codex chat. Keep control of the build.**

[**Get the template**](https://github.com/CodexGameStudio/codex-game-studio/releases/latest/download/Codex-Game-Studio.zip) · [**Build a prompt**](https://codexgamestudio.github.io/site/setup.html) · [**Play the demos**](https://codexgamestudio.github.io/arcade/) · [**Read the guide**](START%20HERE.md)

[![Studio checks](https://github.com/CodexGameStudio/codex-game-studio/actions/workflows/studio-tests.yml/badge.svg)](https://github.com/CodexGameStudio/codex-game-studio/actions/workflows/studio-tests.yml)
[![License MIT](https://img.shields.io/badge/license-MIT-89dfc9)](LICENSE)

</div>

Start with a single idea. Codex interviews you about the player, rules, look, sound and engine, suggests features you may have missed, and presents a roadmap. Choose what to keep, change or delegate. **Production starts after you approve the plan.**

This independent community template runs on your computer. You can direct a game without writing code yourself. You’ll still need to make choices, approve tool access, install any required editor and play the results.

## Start with the launcher

1. [Download the ZIP](https://github.com/CodexGameStudio/codex-game-studio/releases/latest/download/Codex-Game-Studio.zip) and extract it. You need Codex and Python 3.11 or later.
2. On Windows, open **Studio Launcher.pyw** to use the setup in one browser tab without a terminal window. Use **Studio Launcher.cmd** if it does not open. On macOS or Linux, run `python3 launcher.py` in the extracted template. Python with Tk enables the native folder picker.
3. In **Game**, name and describe the game, then choose the engine. If you select **Help me choose**, tell the director where players should be able to run the finished game. The director interviews you before recommending an engine.
4. In Review, select **Save & open Codex**. Check the project and draft. Choose an available model and reasoning level in Codex, then press **Send**. If the desktop link is unavailable, use **Copy draft** and open the game folder manually. [Setup and alternatives](START%20HERE.md)

Use the **Settings** gear for optional changes. Choose your Codex plan for usage guidance or adjust the team, interview, reasoning, Fast advice, verification and first build. **Quick** asks up to three decisions. **Draft for me** requests a proposal. You approve the plan before production.

## Production defaults

The **Director** owns the plan, assignments, integration and your updates. After approval, persistent department chats hold recurring work. The Director opens separate worker chats when an independent task benefits from its own context. Departments never delegate. The Director can opt into native subagents. The template sets no concurrency cap or automatic Fast mode. Reasoning and testing follow the work. [See exactly what each setting does](docs/Launcher.md).

The game bible in `docs/Plan.md` describes the full intended game. It names approved features and maps them to meaningful roadmap checkpoints from **M0** through **M100**, with gaps allowed. Each checkpoint has acceptance and exit tests. The first build proves the biggest remaining risk. New game folders can use `python studio.py roadmap` to check feature coverage, or append a checkpoint ID such as `M25` if that checkpoint exists.

## What the studio adds to a regular chat

| Problem | What the toolkit does |
| --- | --- |
| Rebuilding the setup for every game | Creates an isolated project with skills, specialist definitions and a draft first message. Leaves model and reasoning choices to you. |
| Losing track of parallel work | Records task names and owners in the lead checkout. Rejects a second claim on the same name. |
| Reading long reports repeatedly | Shows the latest results, gaps and outstanding assignments in a short handoff. Full evidence stays local. |
| A build passed, but did anyone play? | Strict verification requires a playtest step and nonempty evidence. You still review what the test proves. |

[See the checks and token measurement](docs/Launcher.md) · [Customize a prompt online](https://codexgamestudio.github.io/site/setup.html)

## [Play the showcase](https://codexgamestudio.github.io/arcade/)

We made these two browser games deliberately small so you can try each core mechanic in a single round. The [arcade](https://codexgamestudio.github.io/arcade/) includes short gameplay clips. Use a desktop keyboard to play.

| [Afterburn · 3D racing](https://codexgamestudio.github.io/arcade/afterburn.html) | [Last Ember · 2D fighting](https://codexgamestudio.github.io/arcade/ember.html) |
| --- | --- |
| [![Hovercraft approaching a neon gate](https://codexgamestudio.github.io/arcade/afterburn.jpg)](https://codexgamestudio.github.io/arcade/afterburn.html) | [![Samurai landing a combo](https://codexgamestudio.github.io/arcade/ember.jpg)](https://codexgamestudio.github.io/arcade/ember.html) |
| Steer through eight of twelve gates as the track speeds up. | Chain sword strikes, launch a diving attack or parry and counter. |

**What the workflow adds.** When the first duel felt slow, we expanded the combat and tested two ways to win. For a larger project, you can plan multiple playable milestones, assign specialist roles, connect editor tools and run project-specific tests after each change. See the [studio workflow](docs/Studio.md) and [engine profiles](docs/Engines.md) for Unity, Godot, Unreal, web and Blender support.

### Included in the template

[Play Driftlight](https://codexgamestudio.github.io/example/), the included puzzle game. Collect three stars and reach the lighthouse. Move with the arrow keys, WASD or touch. Press R to start over. No account or installation is needed to play.

## Already have a project?

Choose **Open project** in the extracted launcher to resume an initialized project. Existing game folders keep their runner. [Preview the interview and guide update](docs/Studio.md#update-an-existing-project) with `update.py`. For a game without studio tools, [adopt the workflow](docs/Studio.md#adopt-an-existing-game).

## What you get

| Tool | How it helps |
| --- | --- |
| [Five Codex skills](.agents/skills/) | `$new-game`, `$engine-setup`, `$game-slice`, `$verify-gameplay` and `$verify-milestone` take you from the interview to release checks. |
| [Six specialist roles](.codex/agents/) | Design, gameplay engineering, technical art, playtesting, performance and builds. Give the Director role instructions for implementation and review. |
| [Engine profiles](docs/Engines.md) | Unity, Godot, Unreal Engine and web projects, plus Blender asset checks and a custom command profile for other engines. |
| [MCP connections](docs/MCP.md) | Read local reports and screenshots. Connect optional editor and asset tools when the game needs them. |
| [Automated checks](docs/Runner.md) | Ask Codex to configure real game tests, run them and show the results. Each project needs its own acceptance cases. |
| [Project settings](docs/Settings.md) | Keep your own model and speed preferences. The template adds no extra concurrency limit. |

## What approval covers

The director records your draft in `docs/Plan.md` inside your game folder. While you decide, the studio pauses its test runner, worktree creation and configuration changes. Changing the pending plan or engine requires another review. The director is responsible for recognizing your explicit approval in chat. Studio commands cannot authenticate a chat reply or prevent unrelated file edits.

Only run projects you trust. Review permissions and third-party tools. Keep secrets, saves and local test output out of public commits. Codex access, optional services, assets and engine licenses have their own requirements and costs.

## Verify or contribute

The example uses Node.js 22.4+ and Edge, Chrome or Chromium for browser automation. To check a clean template, ask Codex to run the [verification steps](docs/Validation.md) or run these from the template folder.

```sh
python -B -m unittest discover -s tests
python studio.py mcp test
python studio.py verify
```

Use `python3` where needed. Passing the example verifies Driftlight only. For a new title ask Codex to follow the [playtest checklist](docs/Playtests.md).

[Report an issue](https://github.com/CodexGameStudio/codex-game-studio/issues) or submit a focused pull request with reproduction steps and test evidence. Remove private data from logs and screenshots first.

## License

[MIT](LICENSE) · Maintained by [Codex Game Studio](https://github.com/CodexGameStudio). Independent community project. No affiliation with or endorsement by OpenAI.
