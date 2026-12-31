"""hn on its own: type High Native and see what it does at once."""

import ast
import os
import re
import sys
import tempfile
from pathlib import Path

from . import __version__, helper, library, runtime, web
from .compiler import Compiler
from .errors import Problem

HELP = """Type High Native and press Enter. Names you set stay until you leave.
An "if" or "try" ends with an empty line, so you can add "otherwise".
Tab finishes a word. Type a word such as  if  on its own to see its shape.
Type  exit  to leave."""


class Session:
    def __init__(self, folder, scratch):
        self.path = Path(folder).resolve() / "shell.hn"      # only a name: nothing is written there
        self.entries = []
        self.namespace = {"rt": runtime, "web": web, "lib": library, "_kinds": {}, "_visitor": {},
                          "_store": runtime.Store(Path(scratch) / "shell.kept.json")}
        web.folder = library.folder = self.path.parent

    def names(self):
        found = re.findall(r"\b(?:set|keep|define|thing|for_each)\s+(?:outside\s+)?([^\W\d]\w*)", "".join(self.entries))
        return sorted({*found, *helper.words()["keywords"], *helper.words()["actions"]})

    def run(self, entry):
        """Returns what is wrong, or None."""
        from .__main__ import explain
        defined = re.findall(r"^\s*(?:define|thing)\s+([^\W\d]\w*)", entry, re.M)
        earlier = [old for old in self.entries                 # defining a name again replaces it
                   if not any(re.match(rf"\s*(?:define|thing)\s+{name}\b", old) for name in defined)]
        before = "".join(text + "\n" for text in earlier)
        offset = before.count("\n")
        compiler = Compiler(self.path)
        compiler.sources[self.path] = before + entry + "\n"

        def shorter(said):                                     # line numbers count from this entry
            return re.sub(r"\b([Ll]ine) (\d+)", lambda m: f"{m[1]} {max(1, int(m[2]) - offset)}", said)

        try:
            code = compiler.compile()
        except Problem as problem:
            return shorter(problem.report(compiler.sources))
        except runtime.End:
            raise
        except Exception as error:
            if not hasattr(error, "problems"):
                return "This nests too deeply for me to read." if isinstance(error, RecursionError) else str(error)
            return shorter("\n\n".join(dict.fromkeys(p.report(compiler.sources) for p in error.problems)))
        if compiler.pages:
            return "A website needs a file. Save it as something.hn and run:  hn something.hn"

        tree = ast.parse(code)
        wanted, fresh = [], True
        for part in tree.body:
            if isinstance(part, (ast.FunctionDef, ast.ClassDef)):
                wanted.append(part)
                continue
            lines = [compiler.where[n][1] for n in range(part.lineno, part.end_lineno + 1) if n in compiler.where]
            if lines:
                fresh = max(lines) > offset
            if fresh:                                          # lines with no place go with the one before
                wanted.append(part)
        tree.body = wanted
        try:
            exec(compile(tree, "<translated>", "exec"), self.namespace)
        except runtime.End:
            raise
        except Exception as error:
            return shorter(explain(error, compiler).report(compiler.sources))
        self.entries = earlier + [entry]
        return None


def finished(entry):
    """Whether this is a whole instruction, or more lines are to come."""
    bare = re.sub(r'"""[\s\S]*?"""|"(?:\\.|[^"\\\n])*"|//[^\n]*', '""', entry).rstrip()
    if '"""' in re.sub(r'"""[\s\S]*?"""', "", entry):
        return False
    if sum(map(bare.count, "([{")) > sum(map(bare.count, ")]}")):
        return False
    if re.match(r"\s*(if|try)\b", bare):
        return False                                           # an empty line ends these
    return bare.endswith((";", "}"))


def shell():
    painted = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    if painted and sys.platform == "win32":
        os.system("")                                          # turns colours on in Windows consoles
    paint = helper.colour if painted else str
    with tempfile.TemporaryDirectory() as scratch:
        session = Session(Path.cwd(), scratch)
        try:
            import readline                                    # arrows and history; not on Windows

            def complete(start, state):
                found = [name for name in session.names() if name.startswith(start)] if start else ["    "]
                return found[state] if state < len(found) else None

            readline.set_completer(complete)
            readline.set_completer_delims(" \t\n(){}[];,:.\"+-*/=")
            readline.parse_and_bind("bind ^I rl_complete" if "libedit" in (readline.__doc__ or "") else "tab: complete")
        except ImportError:
            pass
        print(f'High Native {__version__}. Type "help" for help, "exit" to leave.')
        entry = ""
        while True:
            try:
                line = input("... " if entry else ">>> ")
            except EOFError:
                print()
                return 0
            except KeyboardInterrupt:
                print()
                entry = ""
                continue
            word = line.strip()
            if not entry:
                if word in ("exit", "quit", "exit()", "quit()"):
                    return 0
                if word == "help":
                    print(HELP)
                    continue
                if word in helper.SHAPES and word not in ("stop", "skip"):
                    print(paint(helper.SHAPES[word].replace("|", "")))
                    continue
                if not word:
                    continue
            entry = f"{entry}\n{line}" if entry else line
            if word and not finished(entry):
                continue
            try:
                wrong = session.run(entry)
            except runtime.End:
                return 0
            except KeyboardInterrupt:
                wrong = "Stopped."
            if wrong:
                print(wrong)
            entry = ""
