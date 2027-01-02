# Game development dashboard

The dashboard runs locally with Python 3.9 or later. It shows assignments, progress history, the latest cross-system impact and validation report, and dependency snapshots.

## Start

1. On Windows, open **Start Dashboard.cmd**. From a terminal, run `python -I -B dashboard.py` in this folder.
2. Keep the console open. If the browser does not open, use the localhost URL printed in the console.
3. Choose **Add project**, select the main checkout of a trusted game, then choose **Add & switch**. Use the project menu to switch games.

Add only trusted local folders. The dashboard can run `tools/flow.py` and Beads. It stores the project list and last selection in `~/.game-dev-dashboard/projects.json`. The three-dot button can set the Beads executable or remove a project from the menu. Removing a project from the menu leaves its files intact.

You can also preselect multiple game folders.

```sh
python -I -B dashboard.py --project "/path/to/game" --project "/path/to/another-game"
```

## Read the dashboard

- **Current assignments** uses `python tools/flow.py status` when available. **Raw output** shows the underlying report.
- **Progress history** shows Beads records, including previous closures retained by Beads. Filter by milestone prefix, date, task ID, title, assignee or closure text. The percentage is the share of records currently closed, including cancellations. Reopened tasks leave the closed list. If Beads history is unavailable, the dashboard can show recent Git commits or available validation records under their own labels.
- **Cross-system impact** reads the last saved `.studio/flow/impact.json`, including its baseline, changed and affected systems, unmapped paths, selected checks and recorded results. The timestamp and baseline identify which run the panel represents.
- **Task dependencies** and **System dependencies** display the saved `.studio/flow/beads-tasks.html` and `.studio/flow/dependencies.html` exports. **Regenerate graphs** runs `python tools/flow.py graph` in the selected project. **Refresh** reads status and history.
- Automatic refresh runs while the tab is visible. Unchanged history may be reused for up to two minutes. A failed Beads read marks the last good history stale. Switching projects preserves running dashboard commands.
