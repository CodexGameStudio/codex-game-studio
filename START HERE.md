# Start here

Create a new workspace from the studio template with `python studio.py init "<game folder>"`. Pick a separate folder outside the template and other Git repositories. Open that folder in Codex and appoint your project chat as Director.

## 1. Set up

Ask the Director to finish engine-independent setup. The Director uses the studio commands below from the new game folder, verifies the result and reports actual tool availability. Codex may ask you to trust project hooks.

```sh
python tools/flow.py setup
python -m studio.director register
python -m studio.director status
python tools/flow.py status
python tools/flow.py graph
```

Setup uses Git, Python, npm and Node.js. It installs the pinned Nx and Beads versions locally if needed. Git needs your author identity to create the starter commit. Restart an interrupted setup with the same `setup` command. An existing game with a configured Beads database keeps its issue history.

## 2. Discuss

Describe the game in your own words. Your Director develops a tangible player moment with you, then recommends an engine and platform that fit the design.

## 3. Plan

When you ask for the plan, the Director writes `docs/Game_Master_Plan.md` and presents a revision. Approve the specific scope you want built. The plan records systems, their relationships, fun hypotheses, acceptance criteria and playable milestones.

## 4. Build

The Director dispatches approved, ready work to agents and tools. A worker receives a task, does it, and turns it in. The workflow analyzes downstream impact, validates submissions, and rechecks the integrated result. Play the real route to assess feel, variation, pacing and the overall experience.

For the local dashboard, start the dashboard from the original studio download. Choose **Add project** and select this game's main checkout. [Director workflow](docs/Director.md) · [Studio operations](docs/Studio.md) · [Impact and checks](docs/Impact.md)
