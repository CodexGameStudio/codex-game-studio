# Start a new game

Play the Driftlight example in your browser with the arrow keys, WASD or touch controls. It needs only a browser. [Play Driftlight](https://codexgamestudio.github.io/example/)

To build your own game, you'll need Codex with access to a local project and Python 3.11 or later on your PATH. Install a game engine after choosing one for your game. Git is useful for saving versions and running parallel work.

## Easiest start

From the extracted template, open **Studio Launcher.cmd** on Windows or run `python3 launcher.py` on macOS or Linux. This window needs Python with Tk. Pick a parent folder outside the template, enter a new folder name and type your idea. **Create & open Codex** creates your project and requests a new desktop chat. Check the folder and trust settings, then press **Send** to start planning. If you already used the launcher, skip the manual setup below.

For **Open project**, choose a trusted, initialized game folder. Select **Refresh status** to see its current phase. Your saved idea and preferences stay in the local `.studio` folder. Choosing a team proposes staffing for review. It never grants permissions.

If the desktop link does not work, select **Copy prompt** and open that game folder in Codex. If Tk is unavailable, use the manual path below.

## Manual setup

1. Extract a copy of the template and keep it handy for future games.
2. On Windows, double-click `New Project.cmd` in the template and enter a new game folder. On macOS or Linux, open a terminal in the extracted template and run `python3 studio.py init "$HOME/Games/MyGame"`. Pick a folder outside the template.
3. Open the new game folder in Codex. Review the project instructions and settings when Codex asks whether to trust the folder.

## First chat

You can say **“Let AI cook”** at any point. Codex will recommend answers for the remaining decisions and show them separately from your choices. By question 10 you can hand over the rest, continue in rounds of up to three, or pause. You still approve the plan before production.

Copy this prompt and add your concept. A sentence or two is enough to begin.

```text
$new-game

Act as my studio director. Ask a few questions at a time and suggest
features that fit my idea. Explain the tradeoffs and let me choose
or delegate the engine, art direction and who should do the work.

Show me both the complete game roadmap and the first playable
milestone. Wait for my explicit approval before building.

[Paste your game concept here]
```

## Review and approve

Codex records decisions in `docs/Plan.md`. You can ask for revisions, pause, or approve the plan and authorize production in plain language. To resume the interview, open the same game folder and say `$new-game Resume my interview.`

After approval, Codex sets up the chosen tools in the game folder, implements the agreed milestone and runs the tests for that game. Review the evidence and try the build before expanding the scope. [Studio workflow](docs/Studio.md) · [Codex settings](docs/Settings.md)
