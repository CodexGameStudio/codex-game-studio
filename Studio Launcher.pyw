"""Windows GUI entry point for Studio Launcher."""

import ctypes
import sys

sys.dont_write_bytecode = True

try:
    if sys.version_info < (3, 11):  # noqa: UP036 - start-up check before importing Python 3.11 code
        raise RuntimeError(
            "Install Python 3.11 or newer from python.org, then reopen Studio Launcher."
        )
    from launcher import main

    main()
except (RuntimeError, OSError, ImportError, ValueError) as error:
    ctypes.windll.user32.MessageBoxW(None, str(error), "Codex Game Studio", 0x10)
