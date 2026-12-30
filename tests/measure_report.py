"""Optional local comparison. Install tiktoken separately for this measurement only."""

import os
import subprocess
import sys
from pathlib import Path

import tiktoken

root = Path(__file__).resolve().parents[1]
encoder = tiktoken.get_encoding("o200k_base")
for name, args in [("full", []), ("short", ["--short"])]:
    text = subprocess.check_output(
        [sys.executable, "-B", "studio.py", "latest", *args],
        cwd=root,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONUTF8": "1"},
    ).strip()
    print(name, len(encoder.encode_ordinary(text)), "tokens")
