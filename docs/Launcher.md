# Studio Launcher

1. Extract the template. On Windows, open **Studio Launcher.pyw** or **Studio Launcher.cmd**. On macOS or Linux, run `python3 launcher.py` from the template folder. Enter the destination or use the native folder picker where Tk is available.
2. Choose the game folder and add any design preferences you already have. The idea, camera, style and engine can be discussed after setup. Choose **Review** to see the draft and **Save & open Codex** to create the local studio and open the draft. Review the active folder and send from the chat you want as Director. **Save only** creates the local setup without opening a draft.
3. In the appointed chat, finish [studio setup](Studio.md) and verify [the Director binding](Director.md). Once the workflow is ready, discuss the game and plan the first playable proof. Sending a draft begins the conversation. Production requires the user's explicit scope approval.

Use **Open project** for an existing workspace and **Refresh brief** for its current status. If the desktop link is unavailable, use **Copy draft**, open the game folder in Codex and paste it. The [hosted planner](../site/setup.html) also prepares a copyable draft. [Codex desktop commands and links](https://learn.chatgpt.com/docs/reference/commands)

## Preferences and ownership

**Settings** changes the draft. Design discussion can be guided, focused on the next consequential decision, or delegated into a proposal. Delegation preferences help the Director route work and always include workers and tools for approved execution. The Director assigns ready work in parallel and keeps one owner per overlapping path or shared asset. Include the fun hypothesis and playable acceptance checks in the first build.

Choose the actual model, speed and effort in your Codex client. The launcher displays suggestions. Choose an available account type for account and billing references. [Codex configuration](Settings.md)

## Build handoff

Review the game in `docs/Game_Master_Plan.md` and use `python studio.py roadmap` to verify coverage. The plan may name each milestone with an ID such as M25. The Director uses Beads, isolated worktrees and the Studio coordination commands for assignments. The dashboard shows task state and dependency views. [Director operating guide](Director.md)

Use `python studio.py verify --require-playtest` at playable handoff. It requires a playtest step with evidence. Pair deterministic checks with an actual player route and discuss feel, recovery and the interest of repeating it.
