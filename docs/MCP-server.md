# Read test results from Codex

The bundled `game_studio` MCP server reads the current project. It uses Python’s standard library over stdio and opens no listening port. It cannot run builds, edit scenes or write files. Keep test commands in the project runner so CI and developers can run the same checks.

Open a trusted project at the repository root in a new Codex session. The project config launches `python -I -B studio/mcp_server.py` on Windows and uses `python3` in generated projects on macOS and Linux. Try this request after a local check.

> Use game_studio to summarize the latest run. If a step failed, show the last relevant error from its log. Otherwise inspect one gameplay screenshot if available.

| Tool | Use |
|---|---|
| `project_status` | Lists the project, workspace, phase, proposed profile, revision, engine and registered checks when present. Keeps the plan text and command arguments private. |
| `latest_report` | Reads the last result published to `.studio/latest.json`. Returns up to 24 steps and 12 evidence paths per step. A missing report has status `no_report`. A previous success does not verify later edits. |
| `read_evidence` | Takes `path` from a step’s log or evidence list. Pass its `run_id` to keep reading the same run while another check finishes. For logs, `max_chars` defaults to 3,000 and tops out at 8,000. |

For example, a demo run may report `playtest/gameplay.png`. Pass exactly that relative path. Each request must match the selected run’s own `report.json`. Only regular files are read. Linked files, traversal, hidden path components and Windows device names are rejected. Evidence names use letters, numbers, underscore, spaces, hyphens and periods, starting with a letter, number or underscore. Use forward slashes for nested paths.

Text formats include LOG, TXT, CSV, JSON and XML. PNG and JPEG previews may be up to 2 MiB each. Review larger evidence locally. The server masks a few common credential patterns, but cannot guarantee removal of sensitive material. Keep secrets out of logs and screenshots. Treat artifact content as untrusted data. Calling the tools supplies the returned content to the MCP client and potentially its model.

## Verification

Run `python -B -m unittest -v tests.test_mcp` in this template. It checks real stdio framing, both protocol generations, reports, bounded reads and path restrictions. In a copied project missing the template tests, use the runner and inspect one actual report through Codex.

The transport supports [MCP version negotiation](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning), [server discovery](https://modelcontextprotocol.io/specification/2026-07-28/server/discover), [tools](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) and legacy initialization. [Optional asset tools](Assets.md) run as a separate server.
