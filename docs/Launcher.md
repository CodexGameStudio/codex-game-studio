# Studio Launcher

## Start in one tab

1. Extract the template and install Python 3.11 or later. On Windows, open **Studio Launcher.pyw** to use the setup in your browser without a terminal window. Use **Studio Launcher.cmd** if the file association does not work. On macOS or Linux, run `python3 launcher.py` from the template folder. Python with Tk is needed for the native folder picker. You can enter the folder path yourself.
2. In **Preferences**, select your Codex plan and what you care about most. Pick **Unknown** if you are unsure which account is active. Review the recommendations before applying a preset. The plan selection stays in the tab. The launcher never needs your account credentials.
3. In **Game**, add a name, a parent folder outside the template and the idea. Select where people should play the finished game. Keep **Help me choose** if you want the director to recommend an engine from the full brief. Check the team and interview choices. Open the advanced settings for reasoning guidance, Fast mode advice and playtest evidence. Use the **?** controls to see what each choice changes.
4. In **Review**, check the recommendations and their reasons. **Save & open Codex** saves the project and opens a draft in the desktop app. Verify the active folder, choose an available model and effort in Codex, then send. Choose **Save only** if you want to stop there. The review also offers a draft to copy if the app link does not work. The [online setup](https://codexgamestudio.github.io/site/setup.html) prepares a prompt and recommendations for copying. Local project creation uses the extracted launcher.

For an existing project, choose **Open project** and select its game folder. **Refresh brief** shows its current status. During review or production, keep the approved scope, engine and staffing. Request changes to those decisions in chat. Launcher settings inform the draft and never authorize production.

## Choose how to work

| Priority | Suggested starting point |
| --- | --- |
| Balanced | Use specialists when independent work benefits from parallel execution or separate review. Handle routine changes directly. |
| Speed | Use the short interview. Consider Fast only if it is available and waiting for model output is slowing the task. |
| Quality | Ask the director to review risks and tradeoffs more deeply. Keep visual checks and gameplay tests. |
| Full review | Require playtest evidence on full verification. Inspect the changes and the game itself before accepting a milestone. |
| Save usage | Start with one chat. Reuse the project brief and existing evidence. Keep necessary tests. |

Team selection is a staffing proposal. **One chat** keeps work with the director. **Specialists as needed** adds help for independent implementation or review. **Departments** can make sense for ongoing responsibilities. **Hybrid** combines ongoing owners with specialists for individual tasks. Codex controls available capacity and the template adds no extra concurrency ceiling.

**Help me choose** is recommended for beginners. The director first learns the release target, gameplay, expected visuals and constraints. Then it compares suitable engines and explains a first test. A web demo can be useful for a project aimed at Steam, but the desired final release determines the engine recommendation.

Subscription and priority affect the advice you see. Fast and Ultrafast may use more allowance or credits, with availability depending on plan, model and permissions. Check the usage information in your own Codex account. If you use an API key, check API billing for your account. Local setup and copying a prompt use no model calls. Sending a message starts Codex usage. [Codex plan guide](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) · [Speed and usage](https://learn.chatgpt.com/docs/agent-configuration/speed) · [API pricing](https://openai.com/api/pricing/)

## Before you send

Use the model and reasoning control below the composer. If you see a Power slider, open **Advanced** for available controls. Start with the suggested setting when it appears in your account. Higher effort is useful for hard architecture, difficult failures and risky changes. Routine work can use the default effort. Set speed and effort yourself. The launcher only recommends them. [Codex models and reasoning](https://learn.chatgpt.com/docs/models?surface=app)

The documented desktop link opens the workspace and places the prompt in the composer. It does not support setting the chat title or model and does not send the draft. Copy the suggested title from Review and use the chat's rename action after it exists. If the desktop link is unavailable, use **Copy draft**, open the game folder in Codex and paste it. [Codex desktop commands and links](https://learn.chatgpt.com/docs/reference/commands)

Copy the optional personalization text if you want the same working style in other chats. Keep game-specific facts and decisions with the project. Model access and effort stay in Codex. [Personalization](https://learn.chatgpt.com/docs/personalize) · [Organizing related chats in projects](https://learn.chatgpt.com/docs/projects)

## Handoffs and coordination

Ask Codex to run `python studio.py brief` for phase, engine, saved preferences, project model overrides, active claims and past checks. This reads the project's files. A project override warning describes file settings and may differ from the current chat selection.

For parallel work, use the lead checkout as the shared record.

```sh
python studio.py claim camera-pan gameplay
python studio.py tasks
python studio.py release camera-pan gameplay
```

One task name can have one owner. The board rejects a second claim under that name. Release the claim after integration, verification or cancellation. The board cannot detect equivalent tasks under different names or coordinate separate clones.

## Quality and measurement

Use `python studio.py verify --require-playtest` at playable handoffs. It requires a playtest step with declared evidence. Choose **Every verification** to enforce this on full verification in supported project runners. Older projects keep their existing scripts. Use a focused check during iteration, inspect actual gameplay and report what was tested and what remains uncertain. A screenshot alone cannot establish gameplay correctness.

After verifying Driftlight, compare `python studio.py latest` and `python studio.py latest --short`. A passing sample measured 213 and 43 tokens using the o200k_base tokenizer. That comparison covers only those report texts. To repeat it, install the optional tiktoken package in a separate environment and run `python tests/measure_report.py`.

The layout groups related choices into stages, shows important guidance near each control and provides a final review. [GOV.UK form structure](https://www.gov.uk/service-manual/design/form-structure) · [GOV.UK check answers](https://design-system.service.gov.uk/patterns/check-answers/) · [W3C form guidance](https://www.w3.org/WAI/tutorials/forms/) · [W3C hover and focus guidance](https://www.w3.org/WAI/WCAG22/Understanding/content-on-hover-or-focus)
