# Automated test runner

Blank games start with no commands. During questionnaire and review, the runner reports that production is paused. Use `$new-game` in the current project. After approval, keep the workspace, phase and revision fields in `studio.json` when editing test commands.

From your game's folder, use Python 3.11 or later. Use `python3` if that is the name on your PATH. Run `python studio.py doctor` to inspect the profile and prerequisites. Use `python studio.py run check` while iterating, `python studio.py run playtest` for the player journey and `python studio.py verify` for the configured pipeline. `Verify.cmd` is the Windows double-click shortcut. `python studio.py latest` shows the most recent report. The scripts run locally without a Codex model call.

Use `python studio.py verify --require-playtest` to require a playtest step with declared evidence. Use `python studio.py latest --short` to summarize status and gaps. Check [Launcher and handoffs](https://github.com/CodexGameStudio/codex-game-studio/blob/main/docs/Launcher.md) for details.

## Any engine with an executable or script

Edit `studio.json` to run the project's own commands. For example, this custom profile calls two scripts owned by the game. Supply real checks in those files, or replace the arguments with the game's existing runner.

```json
{
  "name": "My Game",
  "engine": "custom",
  "commands": {
    "check": {
      "argv": ["{python}", "tests/check.py"],
      "requires": ["tests/check.py"],
      "timeout": 90
    },
    "playtest": {
      "argv": ["{python}", "tests/playtest.py", "--out", "{out}"],
      "requires": ["tests/playtest.py"],
      "timeout": 240,
      "evidence": ["state.json", "frames/*.png"],
      "fail_if_output": ["FATAL:"]
    }
  },
  "pipelines": {"verify": ["check", "playtest"]}
}
```

- `argv` is an argument array. Use one item per argument, including paths containing spaces. The runner does not add a shell. It resolves executables through PATH or an explicit path. Treat project code and commands as trusted code only after review.
- `{root}` is the project folder, `{python}` is the current Python executable and `{out}` is a fresh directory for this step. Child processes also receive `STUDIO_ROOT` and `STUDIO_OUT`. `{env:NAME}` reads an environment variable. Native engine discovery fills missing engine variables. Local paths can also be set in the ignored `.studio/local.json` as a map of STUDIO_* engine variable names to paths. Environment variables win.
- `requires` checks input paths. `evidence` requires nonempty files or glob matches relative to the step output. Missing or empty evidence fails even after a zero exit code. Test scripts remain responsible for comparing expected and observed state and exiting nonzero on a mismatch.
- `timeout` is a whole number of seconds, default 180. `fail_if_output` rejects a literal case-insensitive match in captured output. `verify` supports `unity-xml` and `unreal-json` for native reports. [Engine profile details](Engines.md).
- A pipeline runs steps in order, stopping at the first blocked or failed step. Use unique command names. A missing dependency is **blocked** (2), a failed test returns **1**, success **0**. An invalid profile returns 2 before starting. Check the printed run ID and status, since a prior report can still exist after an interrupted command.
- Each run writes `.studio/runs/<id>/report.json`, logs and per-step evidence. `.studio/latest.json` is updated on completion. Keep enough recent evidence for comparison. Run artifacts are excluded from Git and remain on disk until removed.

## Automation

The template's GitHub workflow runs template unit tests, both local MCP smoke checks and the browser demo in a clean checkout on a push, pull request or manual dispatch. Set up your own test workflow if you want to run a game's checks on GitHub. [Template workflow](https://github.com/CodexGameStudio/codex-game-studio/actions/workflows/studio-tests.yml)

For a game, add `python -B studio.py verify` to the existing CI process after restoring the engine and dependencies. Use a suitable runner for licensed editors, GPU tests and device work. A package check needs an explicit build command and a test of the output. Add the corresponding steps to studio.json before claiming that a release was verified.
