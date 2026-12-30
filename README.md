<div align="center">

<img src="site/cover.png" width="100%" alt="Codex Game Studio. A lighthouse over the sunset sea.">

# Codex Game Studio

**Make a game in plain English. You direct the design. Codex handles the code.**

[**Get the template**](https://github.com/CodexGameStudio/codex-game-studio/releases/latest/download/Codex-Game-Studio.zip) · [**Build a prompt**](https://codexgamestudio.github.io/#start) · [**Play the demos**](https://codexgamestudio.github.io/arcade/) · [**Read the guide**](START%20HERE.md)

[![Studio checks](https://github.com/CodexGameStudio/codex-game-studio/actions/workflows/studio-tests.yml/badge.svg)](https://github.com/CodexGameStudio/codex-game-studio/actions/workflows/studio-tests.yml)
[![License MIT](https://img.shields.io/badge/license-MIT-89dfc9)](LICENSE)

</div>

Start with a single idea. Codex interviews you about the player, rules, look, sound and engine, suggests features you may have missed, and presents a roadmap. Choose what to keep, change or delegate. **Production starts after you approve the plan.**

This independent community template runs on your computer. You can direct a game without writing code yourself. You’ll still need to make choices, approve tool access, install any required editor and play the results.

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

[Preview the interview update](docs/Studio.md#update-an-existing-project) from a freshly downloaded template. Keep your game, answers and approval state. No need to start over.

## Start a new game

You can say **“Let AI cook”** at any point. Codex will recommend answers for the remaining decisions and show them separately from your choices. By question 10 you can hand over the rest, continue in rounds of up to three, or pause. You still approve the plan before production.

You need [Codex](https://openai.com/codex/) with local project access and [Python 3.11 or later](https://www.python.org/downloads/) on your PATH. Git is useful for parallel work. You can choose an engine during the interview.

1. [Download the ZIP](https://github.com/CodexGameStudio/codex-game-studio/releases/latest/download/Codex-Game-Studio.zip) and extract it. Keep the template for future games.
2. **Windows** — Double-click `New Project.cmd` and enter a new folder outside the template, such as `C:\Games\MyGame`. **macOS or Linux** — In the extracted folder run `python3 studio.py init "$HOME/Games/MyGame"`.
3. Open **the new game folder** in Codex. Review its instructions and configuration before trusting it. Paste the following into a fresh chat. Replace the game idea with your own.

```text
$new-game

I want a cozy sailing game where I guide lost boats home
by lighting beacons on foggy islands.

Ask about graphics, engine and architecture early. By question 10,
let me delegate the rest, continue or pause. Suggest features that
would make this a complete game. Let me choose the engine,
art direction and team. Show me the roadmap and first playable
milestone. Wait for my approval before building.
```

4. Review the plan and decide what to build first. In this example you might choose how fog affects navigation, whether boats follow your light and what happens if you miss a rescue. Ask for revisions or say “I approve this plan. Start the first milestone.”
5. Try the build. Ask for a change, a regression test and a fresh playthrough. To resume planning later, open the same project and say `$new-game Resume my interview.`

The template keeps your game separate from the browser demo. An existing game can [adopt the workflow](docs/Studio.md#adopt-an-existing-game) without starting over.

## What you get

| Tool | How it helps |
| --- | --- |
| [Five Codex skills](.agents/skills/) | `$new-game`, `$engine-setup`, `$game-slice`, `$verify-gameplay` and `$verify-milestone` take you from the interview to release checks. |
| [Six specialist roles](.codex/agents/) | Design, gameplay engineering, technical art, playtesting, performance and builds. Choose a single chat, temporary specialists or departments where supported. |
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
