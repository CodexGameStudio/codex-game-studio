# Studio Launcher

The launcher lives in the extracted template. It creates local projects without editing global Codex settings. Projects keep their own workflow files. Keep the template separate from your game.

## Your first project

1. Install Python 3.11 or later with Tk. On Windows open **Studio Launcher.cmd**. On macOS or Linux run `python3 launcher.py`. Without Tk, use **New Project.cmd** or the [manual instructions](../START%20HERE.md).
2. Enter a new folder name, choose the parent folder and describe the game. Use **Browse** to change the location. An existing folder is never replaced.
3. Choose **Create & open Codex**. Check the project path, review any trust prompts and press **Send**. **Create only** saves the choices without opening a chat. To resume, use **Open project** in the launcher and select the initialized game folder.

The [desktop chat link](https://learn.chatgpt.com/docs/reference/commands) carries the full folder path and draft message to your OS protocol handler. Do not include secrets. A long draft is saved under `.studio/` with a short reference in the message. If the app or link handler is unavailable, use **Copy prompt** and open the folder manually. Review project files before trusting a folder.

| Setting | What to choose |
| --- | --- |
| Interview | Guided offers a handoff by question 10. Quick asks for up to three decisions. Let AI cook delegates remaining design choices for review. |
| Engine | Help me choose asks for a recommendation. Engine selections are preferences until approved. |
| Team | One chat for simple work. Specialists for independent tasks. Departments for long-running responsibilities. Availability and authorization still apply. |
| First goal | Playable loop for controls and rules, visual prototype for art direction, technical prototype for risky systems. |
| Reports | Concise for short updates or Explain as we go for guidance. |

The launcher stores preferences and your idea locally in `.studio/`. These choices inform the draft. They do not set model, effort, spending or approval permissions. During review or production only report style is adjustable. Request design changes in chat. Older projects can use the external launcher without replacing their scripts. The interview updater covers interview files only. The commands below require a project initialized with 1.2.

## Handoffs and coordination

Use **Refresh status** or ask Codex to run `python studio.py brief`. It reports phase, engine, saved preferences, project model overrides when present, the first ten active claims and past checks. It reads local files, not live agent activity. A project override warning describes file settings, not a running session.

For parallel work the director uses the lead checkout as the shared record. For example:

```sh
python studio.py claim camera-pan gameplay
python studio.py tasks
python studio.py release camera-pan gameplay
```

The local database accepts one owner per task name. A second simultaneous claim with that name fails. Match the owner to release it after integration, verification or cancellation. The board cannot detect equivalent tasks with different names or coordinate separate clones. If a chat stops, check its work before releasing the claim.

## Quality and measurement

Use `python studio.py verify --require-playtest` for playable milestones. It stops if the verify pipeline omits playtest or the step has no required evidence. Normal verification checks the declared outputs. A screenshot alone cannot establish correct gameplay. Inspect the route and a failure case.

After running Driftlight verification in the template, compare `python studio.py latest` with `python studio.py latest --short`. A sample passing report took 213 tokens in full and 43 in short form using o200k_base. Timings and identifiers vary. The short form omits paths and details. Inspect the full report when diagnosing failures. This measures those two texts only. It does not measure overall session cost, time or quality.

To repeat the comparison, install the optional tiktoken package in a separate environment and run `python tests/measure_report.py` after verification. The launcher and project tools do not require it.
