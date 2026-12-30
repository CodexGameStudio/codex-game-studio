# Verify the studio template

Run these commands from the template folder with Python 3.11 or later. On macOS or Linux, substitute `python3` for `python` where needed. The browser playtest needs Node.js 22.4 or later and a local installation of Chrome, Chromium or Edge.

```text
python -B -m unittest discover -s tests
python studio.py mcp test
python studio.py verify
```

| Check | What it covers |
|---|---|
| Unit tests | Template setup, the approval flow, generated engine profiles, report parsing, test commands and tool inputs. |
| MCP smoke test | Both bundled Python servers respond through a local connection. |
| Driftlight verification | The bundled browser game exercises movement, obstacles, star collection, winning, replay and simulated touch controls. |

The GitHub Actions workflow runs these template checks on Windows. [Studio checks](https://github.com/CodexGameStudio/codex-game-studio/actions/workflows/studio-tests.yml)

Native engine setup and gameplay verification depend on your project's editor, version, licensing and test cases. After approving a game, use `python studio.py doctor` to inspect prerequisites and `python studio.py verify` to run the configured checks. Review which steps ran and what each step verified. [Engine profiles](Engines.md) · [Test runner](Runner.md)
