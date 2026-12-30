# Start a new game

Play the Driftlight example in your browser with the arrow keys, WASD or touch controls. It needs only a browser. [Play Driftlight](https://codexgamestudio.github.io/example/)

To build your own game, you'll need Codex with access to a local project and Python 3.11 or later on your PATH. Install a game engine after choosing one for your game. Git is useful for saving versions and running parallel work.

## Easiest start

1. On Windows, open **Studio Launcher.pyw** from the extracted template to use a browser tab without a terminal window. If it does not open, use **Studio Launcher.cmd**. On macOS or Linux, run `python3 launcher.py` from that folder.
2. Choose your Codex plan and priority. Enter your idea and where you want people to play the finished game. **Help me choose** is recommended if you want an engine recommendation. You can use the suggested defaults and adjust any choices before saving.
3. Select **Save & open Codex**. Check the project folder and review the draft. In Codex, choose an available model and reasoning level using the recommendation in Review, then press **Send**. Use the suggested chat title with Codex's rename action after the chat exists.

Choose **Open project** to resume an initialized game and **Refresh brief** to check its phase. For the folder picker, use Python with Tk. You can also enter a path. If the desktop link does not open, use **Copy draft** and open the game folder in Codex yourself. [Launcher guide](docs/Launcher.md)

## Manual setup

1. Extract a copy of the template and keep it handy for future games.
2. On Windows, double-click `New Project.cmd` in the template and enter a new game folder. On macOS or Linux, open a terminal in the extracted template and run `python3 studio.py init "$HOME/Games/MyGame"`. Pick a folder outside the template.
3. Open the new game folder in Codex. Review the project instructions and settings when Codex asks whether to trust the folder.

## First chat

You can say **“Draft for me”** at any point. Codex will recommend answers for the remaining decisions and show them separately from your choices. By question 10 you can hand over the rest, continue in rounds of up to three, or pause. You still approve the plan before production.

Copy this prompt and add your concept. A sentence or two is enough to begin.

```text
$new-game

Act as my studio director. Ask a few questions at a time and suggest
features that fit my idea. Ask where people should play the finished
game before recommending an engine. Explain the tradeoffs and let
me choose or delegate the art direction and staffing.

Show me both the complete game roadmap and the first playable
milestone. Wait for my explicit approval before building.

[Paste your game concept here]
```

## Review and approve

Codex records decisions in `docs/Plan.md`. You can ask for revisions, pause, or approve the plan and authorize production in plain language. To resume the interview, open the same game folder and say `$new-game Resume my interview.`

After approval, Codex sets up the chosen tools in the game folder, implements the agreed milestone and runs the tests for that game. Review the evidence and try the build before expanding the scope. [Studio workflow](docs/Studio.md) · [Codex settings](docs/Settings.md)
