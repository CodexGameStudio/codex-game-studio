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
