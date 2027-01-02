"""Opt-in end-to-end smoke using the real Beads executable, Nx, and isolated Git data."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

studio = Path(__file__).resolve().parents[1]
env = dict(os.environ, CODEX_THREAD_ID="studio-test-director-401",
           GIT_AUTHOR_NAME="Studio fixture", GIT_AUTHOR_EMAIL="fixture@example.test",
           GIT_COMMITTER_NAME="Studio fixture", GIT_COMMITTER_EMAIL="fixture@example.test",
           NX_DAEMON="false")

def run(cwd, *args, expect=0):
    print(">", *args, flush=True)
    proc = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True,
                          encoding="utf8", errors="replace")
    if proc.returncode != expect:
        raise RuntimeError(f"Unexpected exit {proc.returncode}, expected {expect} in {cwd}."
                           f"\n{proc.stdout[-2200:]}\n{proc.stderr[-2500:]}")
    return proc.stdout

def flow(cwd, *args, expect=0):
    return run(cwd, sys.executable, "-I", "-B", "tools/flow.py", *args, expect=expect)


def exercise(area):
    game = area / "Flow Proof"
    run(studio, sys.executable, "studio.py", "init", str(game))
    print("Fixture:", game, flush=True)
    flow(game, "setup")
    run(game, sys.executable, "-m", "studio.director", "register")
    flow(game, "setup", "--no-install")
    flow(game, "status")
    flow(game, "graph")
    config_path = game / "studio.json"
    conf = json.loads(config_path.read_text(encoding="utf8"))
    conf.update(phase="production", engine="custom", commands={
        "check": {"argv": ["{python}", "check_fixture.py"], "requires":["check_fixture.py"], "timeout":20}
    }, pipelines={"verify":["check"]})
    config_path.write_text(json.dumps(conf), encoding="utf8")
    (game / "check_fixture.py").write_text(
        "from pathlib import Path\nassert Path('gameplay.txt').read_text().strip() == 'engaging'\n",
        encoding="utf8",
    )
    (game / "gameplay.txt").write_text("engaging\n", encoding="utf8")
    systems = {"systems":{"play":{"paths":["gameplay.txt","check_fixture.py"],"checks":["check"]}},
               "relationships":[]}
    (game / "workflow/systems.json").write_text(json.dumps(systems), encoding="utf8")
    run(game, "git", "add", "-A")
    run(game, "git", "commit", "-m", "Prepare isolated playable test")
    t1 = json.loads(flow(game, "bd", "create", "Player choice", "-l", "approved", "--json"))["id"]
    t2 = json.loads(flow(game, "bd", "create", "Follow-up", "-l", "approved", "--json"))["id"]
    t3 = json.loads(flow(game, "bd", "create", "Overlapping task", "-l", "approved", "--json"))["id"]
    flow(game, "bd", "dep", "add", t2, t1)
    flow(game, "assign", t2, "--worker", "tester", "--scope", "check_fixture.py", expect=2)
    data = json.loads(flow(game, "assign", t1, "--worker", "builder", "--scope", "gameplay.txt"))
    work = Path(data["worktree"])
    flow(game, "assign", t3, "--worker", "other", "--scope", "gameplay.txt", expect=2)
    (work / "gameplay.txt").write_text("tedious\n", encoding="utf8")
    flow(work, "submit", expect=2)
    flow(game, "assign", t2, "--worker", "tester", "--scope", "check_fixture.py", expect=2)
    (work / "gameplay.txt").write_text("engaging\n\n", encoding="utf8")
    flow(work, "submit")
    flow(game, "integrate", t1)
    assert (game / "gameplay.txt").read_text(encoding="utf8") == "engaging\n\n"
    assert t2 in flow(game, "bd", "ready", "--json")
    flow(game, "graph")
    assert t1 in (game / ".studio/flow/beads-tasks.html").read_text(encoding="utf8")
    assert "Player choice" in flow(game, "bd", "show", t1, "--json")
    print("FLOW SMOKE PASSED", game, flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="studio-flow-proof-") as folder:
        exercise(Path(folder))
