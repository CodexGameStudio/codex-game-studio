# Studio Launcher

## Start in one tab

1. Extract the template and install Python 3.11 or later. On Windows, open **Studio Launcher.pyw** to use the setup in your browser without a terminal window. Use **Studio Launcher.cmd** if the file association does not work. On macOS or Linux, run `python3 launcher.py` from the template folder. Python with Tk is needed for the native folder picker. You can enter the folder path yourself.
2. In **Game**, add a name, a parent folder outside the template and your idea. Pick the game view and art style separately, or let the Director recommend them. Add visual details for a custom camera, palette or mood. Choose an engine. **Help me choose** asks where players should be able to run the finished game. The Director interviews you about the full game before comparing engines.
3. Open the **Settings** gear if you want to change the studio defaults. Use the **?** controls to see what each choice changes. Your Codex plan selection supplies cost guidance, and **Unknown** is available if you are unsure.
4. In **Review**, check the prompt and recommendations. **Save & open Codex** creates or updates the local studio setup and opens a draft in the desktop app. Verify the active folder, choose an available model and effort in Codex, then send. Choose **Save only** to save without opening a draft. Use **Copy draft** if the desktop link does not work. The [online setup](https://codexgamestudio.github.io/site/setup.html) prepares a prompt and recommendations for copying.

For an existing project, choose **Open project** and select its game folder. **Refresh brief** shows its current status. During review or production, ask the Director in chat before changing approved scope, engine or staffing. Launcher settings guide the draft. [Update interview and guide files](Studio.md#update-an-existing-project) with `update.py`. Older projects keep their own runner.

## Optional settings

| Setting | What it controls |
| --- | --- |
| Codex plan | Usage and billing guidance based on the account type you select. |
| Team | The approved Director coordinates departments with ongoing work and separate worker chats when useful. Team changes go into the plan for your review. |
| Interview | **Guided** works through the important decisions, **Quick** asks up to three, and **Draft for me** asks for a proposal. |
| Reasoning | Keep routine changes direct and invest more effort in architecture, difficult failures and irreversible changes. |
| Fast mode advice | Decide whether to consider Fast when model response time holds up useful work. The launcher keeps your actual speed setting. |
| Playtest evidence | Decide when to require a full verification run to include playtest evidence. |
| First build | **Director recommends** uses the game's biggest remaining risk to choose what to prove first. |

After approval, the Director coordinates the studio, integrates work and reports results. Persistent department chats serve recurring responsibilities. The Director opens temporary, separate worker chats when an independent task benefits from its own context. Departments never delegate. Native subagents are optional and used only by the Director. The studio adds no simultaneous-agent cap. Actual capacity depends on the client and workspace. A fresh project sets `agents.enabled = false` unless you choose a team with subagents before creating it. The online planner and a reopened project only change the proposed instructions. They leave existing Codex configuration intact. For existing games, ask Codex to check the project setting before opting in. [Subagent configuration](https://learn.chatgpt.com/docs/agent-configuration/subagents)

The launcher makes no model requests and does not require your account credentials. Sending a message starts Codex usage. Fast and Ultrafast can use more of your allowance or credits. API key sessions are billed separately. Review your account and available speed options before starting a large run. [Codex plan guide](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) · [Speed and usage](https://learn.chatgpt.com/docs/agent-configuration/speed) · [API pricing](https://openai.com/api/pricing/)

## Before you send

Use the model and reasoning control below the composer. If you see a Power slider, open **Advanced** for available controls. Start with the suggested setting when it appears in your account. Higher effort is useful for hard architecture, difficult failures and risky changes. Routine work can use the default effort. Set speed and effort yourself. The launcher only recommends them. [Codex models and reasoning](https://learn.chatgpt.com/docs/models?surface=app)

The documented desktop link opens the workspace and places the prompt in the composer. It does not support setting the chat title or model and does not send the draft. Copy the suggested title from Review and use the chat's rename action after it exists. If the desktop link is unavailable, use **Copy draft**, open the game folder in Codex and paste it. [Codex desktop commands and links](https://learn.chatgpt.com/docs/reference/commands)

Copy the optional personalization text if you want the same working style in other chats. Keep game-specific facts and decisions with the project. Model access and effort stay in Codex. [Personalization](https://learn.chatgpt.com/docs/personalize) · [Organizing related chats in projects](https://learn.chatgpt.com/docs/projects)

## Handoffs and coordination

Ask Codex to run `python studio.py brief` for phase, engine, saved preferences, project model overrides, active claims and past checks. This reads the project's files. A project override warning describes file settings and may differ from the current chat selection.

When the Director assigns parallel work, use the lead checkout as the shared record.

```sh
python studio.py claim camera-pan gameplay
python studio.py tasks
python studio.py release camera-pan gameplay
```

One task name can have one owner. The board rejects a second claim under that name. Release the claim after integration, verification or cancellation. The board cannot detect equivalent tasks under different names or coordinate separate clones.

## Game bible, roadmap and verification

Review the game bible and the full named feature list in `docs/Plan.md`. The roadmap maps each approved feature to meaningful checkpoints from M0 through M100 and allows gaps between IDs. Each checkpoint includes acceptance and exit tests. The Director recommends the first build from the risks that still need proving.

Run `python studio.py roadmap` in a new game folder to validate coverage. To inspect a checkpoint, append its ID, for example `python studio.py roadmap M25` if M25 is in the roadmap. The check validates the plan's coverage. Test a playable build to verify the implementation.

Use `python studio.py verify --require-playtest` at playable handoffs. It requires a playtest step with declared evidence. Choose **Every verification** to enforce this on full verification in supported project runners. Older projects keep their existing scripts. Use a focused check during iteration, inspect actual gameplay and report what was tested and what remains uncertain. A screenshot alone cannot establish gameplay correctness.

After verifying Driftlight, compare `python studio.py latest` and `python studio.py latest --short`. A passing sample measured 213 and 43 tokens using the o200k_base tokenizer. That comparison covers only those report texts. To repeat it, install the optional tiktoken package in a separate environment and run `python tests/measure_report.py`.

The layout keeps required game details and final review in two steps, with advanced choices in Settings and explanations beside each control. [GOV.UK form structure](https://www.gov.uk/service-manual/design/form-structure) · [GOV.UK check answers](https://design-system.service.gov.uk/patterns/check-answers/) · [W3C form guidance](https://www.w3.org/WAI/tutorials/forms/) · [W3C hover and focus guidance](https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus)
