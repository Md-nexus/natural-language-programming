"""Starts High Native by its file path, as double-clicking does, wherever it is installed."""

import sys
from pathlib import Path

# The folder holding highnative, not highnative itself, or its files would hide Python's own.
sys.path[0] = str(Path(__file__).resolve().parent.parent)

try:
    from highnative.__main__ import main
except ImportError as error:
    print(f"High Native needs one more thing installed ({error.name}).")
    print(f'Run:  "{sys.executable}" -m pip install lark regex')
    if "--open" in sys.argv:
        input("Press Enter to close.")
    sys.exit(1)

sys.exit(main(sys.argv[1:]))
