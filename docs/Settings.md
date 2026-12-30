# Codex settings for game projects

Open the actual game folder in Codex. Review `AGENTS.md` and the project configuration before trusting it. The project inherits your Codex model, reasoning effort, speed and web search preferences. [Project configuration](../.codex/config.toml)

| Control | How to use it |
|---|---|
| Model and reasoning | Start with your usual coding model. Use more reasoning for a hard architecture decision, a risky migration or a subtle bug. |
| Speed | Use your client's speed control if available. Build and playtest time still depends on the engine and hardware. |
| Permissions | The project uses workspace writes and asks for approval when a command needs broader access. Review action and tool prompts before accepting them. |
| Tools | The bundled `game_studio` MCP server reads project status and results. Enable optional integrations for the tools your game uses. [MCP integrations](MCP.md) |
| Parallel work | Ask for help on independent work, such as a separate regression test and a UI fix. The template leaves concurrency to Codex. [When to split work](Studio.md#choose-a-chat-or-subagent) |

## Starting a chat

Use `$new-game` for a fresh concept or to resume an interview. Use `$engine-setup` for an existing or approved game, `$game-slice` to implement an agreed change, and `$verify-gameplay` or `$verify-milestone` to check the result. [Studio workflow](Studio.md)

Codex can run `python studio.py doctor` to inspect prerequisites and `python studio.py mcp list` to see configured integrations. On macOS or Linux, use `python3` if that is the executable on your PATH. Start a fresh chat after changing tool configuration.

## A starting point for each goal

These suggestions apply to your first conversation. Use the model and reasoning control under the message box. If you see Power, choose Advanced. Check available options in your own workspace. [Model and effort guide](https://learn.chatgpt.com/docs/models?surface=app) · [Speed and usage](https://learn.chatgpt.com/docs/agent-configuration/speed)

| Goal | Start with | When to change it |
| --- | --- | --- |
| Balanced | Your current model, Medium if available, Standard speed | Try GPT-6.3 Astra if available for a demanding engine comparison or architecture decision. |
| Speed | Default effort, short interview | Try Fast if waiting for model output is delaying useful work. Check usage first. |
| Quality | Astra if available, Medium, visual review | Increase reasoning for risky design or technical choices. Test the player experience in the game. |
| Full review | A capable reasoning model, Standard speed | Increase effort on complex reviews. Require proof of each full test, including a recorded playtest. |
| Save usage | An efficient available model, default effort, one chat | Increase effort if repeated failures are wasting more time than a deeper diagnosis. |

Check **Settings → Usage** for your current account. For API key billing check [API prices and usage](https://openai.com/api/pricing/). Presets cannot enforce a spending limit. Selecting a plan in the launcher does not sign in, change plans or authorize purchases.

## Personalization

In the launcher, open **Review → Personalize Codex** to copy guidance tailored to your goal. Keep personal instructions short and useful across projects. Here is a general example.

> Follow my instructions, preserve existing work and label assumptions. Handle routine edits directly. Use extra effort or authorized agents when they save time or catch a specific risk. Give each task one owner. Report what actually ran, what passed or failed, and what remains uncertain.

Keep a game's style, release target, spending permissions and approved scope in the game project. [Personalize Codex](https://learn.chatgpt.com/docs/personalize)
