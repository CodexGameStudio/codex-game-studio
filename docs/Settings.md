# Codex settings for game projects

Open the actual game folder in Codex. Review `AGENTS.md` and the project configuration before trusting it. The project uses your Codex model, reasoning effort, speed and web search settings. Check existing project overrides with `python studio.py brief`. [Project configuration](../.codex/config.toml)

| Control | How to use it |
|---|---|
| Model and reasoning | Start with your usual coding model. Use more reasoning for a hard architecture decision, a risky migration or a subtle bug. |
| Speed | Start at your normal speed. Consider Fast when waiting for model output is the bottleneck. Engine builds and playtests have their own run times. |
| Permissions | The project uses workspace writes and asks for approval when a command needs broader access. Review action and tool prompts before accepting them. |
| Tools | The bundled `game_studio` MCP server reads project status and results. Enable optional integrations for the tools your game uses. [MCP integrations](MCP.md) |
| Parallel work | After approval, the Director coordinates persistent department chats for recurring responsibilities and separate worker chats for independent tasks. The new project sets `agents.enabled = false` by default. Choosing a team with subagents before creating a folder opts into this project setting. Only the Director may assign them under studio rules. Codex controls runtime capacity. |

## Starting a chat

Use `$new-game` for a fresh concept or to resume an interview. Use `$engine-setup` for an existing or approved game, `$game-slice` to implement an agreed change, and `$verify-gameplay` or `$verify-milestone` to check the result. [Studio workflow](Studio.md)

Codex can run `python studio.py doctor` to inspect prerequisites and `python studio.py mcp list` to see configured integrations. On macOS or Linux, use `python3` if that is the executable on your PATH. Start a fresh chat after changing tool configuration.

## Before the first message

Use the model and reasoning control under the message box. If you see Power, choose **Advanced**. Use your usual coding model and default effort for the first chat. Increase effort when a hard engine comparison, complex architecture decision or risky migration deserves more analysis. The suggested title is for the chat's rename action after it starts. [Model and effort guide](https://learn.chatgpt.com/docs/models?surface=app) · [Codex desktop commands and links](https://learn.chatgpt.com/docs/reference/commands)

Use the launcher's **Settings** gear to choose your Codex plan for usage advice and review reasoning and Fast mode guidance. Your Codex client or workspace determines which controls are available. Check **Settings → Usage** before a large run. API key sessions use separate billing. [Codex plan guide](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan) · [Speed and usage](https://learn.chatgpt.com/docs/agent-configuration/speed) · [API pricing](https://openai.com/api/pricing/)

## Personalization

In the launcher, open **Review → Personalize Codex** to copy general studio guidance. Keep personal instructions short and useful across projects. Here is a general example.

> Follow my instructions, preserve existing work and label assumptions. Handle routine edits directly. Use extra effort when the work warrants it. Let the Director assign independent tasks to a named owner with a clear check for completion. Report what actually ran, what passed or failed, and what remains uncertain.

Keep a game's style, release target, spending permissions and approved scope in the game project. [Personalize Codex](https://learn.chatgpt.com/docs/personalize)
