# Codex and integration settings

The template enables Codex's native multi-agent feature and project lifecycle hooks. It supplies project-level roles for design, implementation, art, performance, QA and builds. Worker roles inherit the client-selected model and reasoning by default. Spend effort on uncertainty, coupling, the player outcome and recovery cost. Retain the user's reasoning, speed and permissions settings. [Codex config reference](https://learn.chatgpt.com/docs/config-file/config-reference) · [Subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents)

The studio has no usage or worker quota. The host and account still determine available capacity. Dispatch independent eligible work together, use dependencies and ownership to avoid collisions, and lend idle capacity to verification where it can catch distinct problems. Group closely coupled edits with one owner.

Use project tools and integrations for their real operations. Prefer maintained local CLI or engine automation for repeatable actions. The configuration includes the small Studio status MCP service and optional editor, asset and browser bridges. Confirm the project, capability and relevant operation before relying on a bridge. See [MCP integration](MCP.md) and [the Director guide](Director.md).

Configured hooks require client trust. The hooks add phase and role context without running a model, creating issues, launching workers or scanning the repository. Use the client's hook review. The workflow also works through its explicit commands. [Codex hook configuration](https://learn.chatgpt.com/docs/hooks)
