"""Runs one program inside the playground (Pyodide, in a web worker)."""

import builtins
import getpass
import os
import sys

# Each run moves to the work folder, so remember where High Native is.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def run(folder, name, mode, ask):
    """ask(question, secret) gives what the visitor typed."""
    for loaded in [m for m in sys.modules if m.split(".")[0] == "highnative"]:
        del sys.modules[loaded]                          # every run starts fresh
    from highnative import runtime
    from highnative.__main__ import run as run_program, translate

    def tell(store):                                     # there is no file for a visitor to delete here
        if not store.told:
            print("(Using what was saved last time. To start fresh, press Forget saved values.)", flush=True)
        store.told = True

    runtime.Store.tell = tell

    os.chdir(folder)
    builtins.input = lambda question="": ask(str(question), False)
    getpass.getpass = lambda question="": ask(str(question), True)
    sys.stdin.isatty = lambda: True                      # so passwords are asked through getpass
    compiler, code, problem = translate(name)
    if not problem and compiler.pages and mode != "--check":
        print("Websites don't run in the playground yet. Press Check to look for mistakes,\n"
              "or run the program on your computer.")
        return 0
    return run_program(name, mode)
