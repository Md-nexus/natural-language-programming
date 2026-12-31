"""Starts High Native from anywhere: python hn.py program.hn"""

import sys

try:
    from highnative.__main__ import main
except ImportError as error:
    print(f"High Native needs one more thing installed ({error.name}).")
    print(f'Run:  "{sys.executable}" -m pip install -r requirements.txt')
    if "--open" in sys.argv:
        input("Press Enter to close.")
    sys.exit(1)

sys.exit(main(sys.argv[1:]))
