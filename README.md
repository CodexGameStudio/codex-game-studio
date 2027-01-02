# Codex Game Studio

Run a game project with one Codex Director, delegated production, and a playable result you can judge. The Director owns creative work and acceptance. Workers and tools handle delivery, targeted tests, and integration operations.

[Studio homepage](https://codexgamestudio.github.io/codex-game-studio/) · [Download the current studio](https://github.com/CodexGameStudio/codex-game-studio/archive/refs/heads/main.zip) · [Dashboard guide](dashboard/README.md)

## Start a game

Use Codex, Git and Python 3.11 or later. Install a [Node.js version supported by Nx](https://nx.dev/docs/technologies/node/introduction) and configure your Git author identity for the local starter commit. From the downloaded studio folder, make a separate game checkout.

```sh
python studio.py init "/path/to/my-game"
```

Open the new game folder in Codex. In the chat you appoint as Director, say **“Finish studio setup and lead this game with me.”** The Director provisions and verifies Nx and the project’s Beads database, binds the local chat, and starts the creative conversation once setup is ready. See [Start here](START%20HERE.md) for the equivalent commands.

## How the studio works

| Phase | What you get |
| --- | --- |
| Setup | Local infrastructure, a Git baseline, an empty Beads queue, and a Director binding. The game engine stays undecided. |
| Discussion | A concrete player scenario, the decisions that make it interesting, and technical choices tied to what the game needs. |
| Master plan | One game bible with system contracts, a proof-of-fun experiment, a release roadmap, and a first milestone you can approve. |
| Build | Parallel execution across eligible assignments, isolated worktrees, tested submissions, integrated checks, and a real playtest. |

Every mechanic, feature, and system carries a player-facing purpose and a testable result. Check what the player learns, what changes on repeat attempts, how failure recovers, and where repetition becomes tedious. Technical work names the experience or reliability it supports. Spend effort where it changes the game, removes risk, or shortens delivery. Reuse existing tools and evidence when they cover the same change.

Beads owns task state and dependencies. Nx and `workflow/systems.json` describe system relationships. The workflow follows changed paths into downstream systems and runs the applicable checks once. A finished worker handoff is validated against the integration checkout before Beads closes it. [Director workflow](docs/Director.md) · [Cross-system impact](docs/Impact.md)

## Local dashboard

Start `dashboard/Start Dashboard.cmd` on Windows, or run `python -I -B dashboard/dashboard.py` from the studio folder. Add the game's main checkout. The dashboard reads Beads history, assignments, latest impact and validation, and task and system dependency exports. Use it only with trusted local projects. [Dashboard guide](dashboard/README.md)

## Verify this template

```sh
npm ci
python -B -m unittest discover -s tests
python -B studio.py mcp test
python -B studio.py verify
```

Driftlight is the included example for checking the template's browser testing and capture pipeline. Game projects configure their own engine, checks, player routes, and evidence. [MIT license](LICENSE)
