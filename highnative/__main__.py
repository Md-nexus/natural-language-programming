"""hn program.hn [--check | --python], or python3 -m highnative program.hn"""

import os
import sys
import tempfile
from pathlib import Path

from . import __version__, accounts, desktop, libraries, library, publish, runtime, web
from .visitors import Visitors
from .compiler import Compiler, Problems
from .errors import Problem

USAGE = """Use: hn program.hn
     hn                          type High Native and see it run at once
     hn --edit [program.hn]      write in the editor, with colours and the writing helper
     --check    look for mistakes without running
     --python   show the translated Python
     --test     run every action whose name starts with test_
     hn --version
     hn --publish [--server] program.hn [folder]     make a website ready to put online
     hn --accounts program.hn list | reset NAME | delete NAME
     hn --install <folder or https address>   add a library
     hn --setup             make double-clicking a .hn file run it
     hn --remove-setup      undo that"""


def end_program():
    raise runtime.End()


runtime.end_program = end_program


def translate(path):
    """Returns (compiler, code, None), or (compiler, None, what is wrong)."""
    compiler = Compiler(Path(path).resolve())
    try:
        return compiler, compiler.compile(), None
    except Problem as problem:
        return compiler, None, problem.report(compiler.sources)
    except Problems as found:
        return compiler, None, "\n\n".join(dict.fromkeys(p.report(compiler.sources) for p in found.problems))
    except RecursionError:
        return compiler, None, "This program nests too deeply for me to read."


def start(compiler, code, store):
    """Runs the translated program and returns what it defined."""
    namespace = {"rt": runtime, "web": web, "_store": store, "_kinds": {}, "_visitor": {}, "lib": library}
    web.folder = library.folder = compiler.path.parent
    try:
        exec(compile(code, "<translated>", "exec"), namespace)
    except runtime.Asked:
        pass  # testing: the program reached its first question, so go on to the tests
    return namespace


def website(compiler, namespace):
    web.sections = compiler.sections
    web.site_css = compiler.css
    for address, path in compiler.style_files.items():       # pictures and fonts the styles name
        (web.pictures if address.startswith("/pictures/") else web.shared)[address] = path
    title = compiler.path.stem.replace("_", " ").capitalize()
    report = lambda error: explain(error, compiler).report(compiler.sources)
    visitors = Visitors(compiler.path.with_suffix(".visitors.json"), namespace["_visitor"])
    return web.Site(compiler.pages, namespace, report, title, visitors)


def serve(compiler, namespace, idle=None):
    """Runs the website, and builds it again each time a file of it is saved."""
    latest = [compiler]

    def files():
        folder = latest[0].path.parent
        found = set(latest[0].sources)
        for kind in ("hn", "py", "css", "js", "html"):
            found.update(folder.glob(f"*.{kind}"))
            found.update(folder.glob(f"hn_libraries/*/*.{kind}"))
        return found

    def rebuild():
        new, code, problem = translate(compiler.path)
        latest[0] = new
        if problem:
            return None, problem
        if not new.pages:
            return None, "The program has no pages now. Stop it and run it again."
        runtime._modules.clear()
        try:
            store = runtime.Store(new.path.with_suffix(".kept.json"))
            return website(new, start(new, code, store)), None
        except (Exception, runtime.End) as error:
            return None, explain(error, new).report(new.sources)

    return web.serve(website(compiler, namespace), files, rebuild, idle)


def run(path, mode=""):
    compiler, code, problem = translate(path)
    if problem:
        print(problem)
        return 1

    for warning in compiler.warnings:
        print("Warning. " + warning.report(compiler.sources) + "\n")
    if mode == "--python":
        print(code, end="")
        return 0
    if mode == "--check":
        print("No mistakes found.")
        return 0

    try:
        testing = runtime.testing = mode == "--test"
        # Tests start from fresh saved values and leave the real ones alone.
        scratch = tempfile.TemporaryDirectory() if testing else None
        store = runtime.Store(Path(scratch.name) / "test.kept.json" if testing
                              else compiler.path.with_suffix(".kept.json"))
        namespace = start(compiler, code, store)
        if testing:
            return run_tests(compiler, namespace)
        if compiler.pages:
            return serve(compiler, namespace)
    except runtime.End:
        if mode == "--test":
            print("The program ended before the tests could run.")
            return 1
    except runtime.Failure as failure:
        print(explain(failure, compiler).report(compiler.sources))
        return 1
    except KeyboardInterrupt:
        print()
        return 130
    except Exception as error:
        print(explain(error, compiler).report(compiler.sources))
        return 1
    return 0


def run_tests(compiler, namespace):
    names = [n for n, a in compiler.actions.items() if n.startswith("test_") and not a.thing
             and not a.from_elsewhere and len(a.inputs) == len(a.defaults)]
    failed = 0
    for name in names:
        try:
            result = namespace[f"a_{name}"]()
            if hasattr(result, "__next__"):
                list(result)
        except runtime.Asked:
            failed += 1
            print(f"Failed: {name}\nA test can't ask a question. Give it the value instead.\n")
        except (Exception, runtime.End) as error:
            failed += 1
            print(f"Failed: {name}\n{explain(error, compiler).report(compiler.sources)}\n")
        else:
            print(f"Passed: {name}")
    if not names:
        print("There are no tests. Name an action test_something to make one.")
    else:
        print(f"{len(names) - failed} passed, {failed} failed.")
    return 1 if failed else 0


def opened(path):
    """A double-clicked file: run it, then keep the window so the person can read it."""
    try:
        full = Path(path).resolve()
        os.chdir(full.parent)
        if not desktop.trusted(full, lambda: desktop.ask_in_window(full)):
            return 0
        return run(path)
    finally:
        try:
            input("\nPress Enter to close.")
        except (EOFError, KeyboardInterrupt):
            pass


def opened_website(path):
    """A double-clicked website: no window, so problems are shown in a message box."""
    path = Path(path).resolve()
    os.chdir(path.parent)
    if not desktop.trusted(path, lambda: desktop.ask_in_box(path)):
        return 0
    compiler, code, problem = translate(path)
    if not problem and not compiler.pages:
        problem = "I found no pages in this file."
    if not problem:
        try:
            namespace = start(compiler, code, runtime.Store(path.with_suffix(".kept.json")))
            # A hidden browser tab may only check in once a minute, so allow several.
            if not serve(compiler, namespace, idle=float(os.environ.get("HN_IDLE") or 300)):
                return 0
            problem = "I couldn't start the website: the ports I tried are all in use."
        except runtime.End:
            return 0
        except (Exception, KeyboardInterrupt) as error:
            problem = explain(error, compiler).report(compiler.sources)
    print(problem)
    desktop.tell(problem)
    return 1


def explain(error, compiler):
    """Turns a Python error into a message about the line in the source."""
    place = (None, None)
    trace = error.__traceback__
    while trace:
        if trace.tb_frame.f_code.co_filename == "<translated>":
            place = compiler.where.get(trace.tb_lineno, place)
        trace = trace.tb_next
    if isinstance(error, runtime.Failure):
        message = str(error)
    elif isinstance(error, NameError):
        name = (error.name or str(error).split("'")[1]).split("_", 1)[-1]
        message = f'"{name}" has no value yet.'
    elif isinstance(error, RecursionError):
        message = "An action kept running itself and never finished."
    elif isinstance(error, OverflowError):
        message = "That number is too big to work out."
    else:
        message = f"Something went wrong: {error}"
    return Problem(message, place[0], place[1])


def main(arguments):
    # Currency signs must print on consoles and pipes that don't default to UTF-8.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    if arguments == ["--shell"] or (not arguments and sys.stdin and sys.stdin.isatty()):
        from .shell import shell
        return shell()
    if arguments[:1] == ["--edit"] and len(arguments) <= 2:
        from .editor import edit
        return edit(*arguments[1:])
    if arguments == ["--version"]:
        print(f"High Native {__version__}")
        return 0
    if arguments in (["--setup"], ["--remove-setup"]):
        worked, said = desktop.setup(remove=arguments == ["--remove-setup"])
        print(said)
        return 0 if worked else 1
    if arguments[:1] == ["--open"] and len(arguments) == 2:
        return opened(arguments[1])
    if arguments[:1] == ["--open-website"] and len(arguments) == 2:
        return opened_website(arguments[1])
    if arguments[:1] == ["--publish"]:
        rest = [a for a in arguments[1:] if a != "--server"]
        if len(rest) not in (1, 2):
            print(USAGE)
            return 2
        worked, said = publish.publish(rest[0], rest[1] if len(rest) == 2 else None, "--server" in arguments)
        print(said)
        return 0 if worked else 1
    if arguments[:1] == ["--accounts"]:
        rest = arguments[1:]
        if not (rest[1:] == ["list"] or (len(rest) == 3 and rest[1] in ("reset", "delete"))):
            print(USAGE)
            return 2
        try:
            worked, said = accounts.manage(Path(rest[0]).resolve().with_suffix(".accounts.json"), *rest[1:])
        except runtime.Failure as failure:
            worked, said = False, str(failure)
        print(said)
        return 0 if worked else 1
    start = next((i for i, a in enumerate(arguments) if not a.startswith("--")), len(arguments))
    modes, files = arguments[:start], arguments[start:start + 1]
    rest = arguments[start + 1:]
    if rest and rest[0] in ("--check", "--python", "--test"):
        modes, rest = modes + rest[:1], rest[1:]
    library.program_arguments[:] = rest
    if modes == ["--install"] and len(files) == 1:
        worked, said = libraries.install(files[0])
        print(said)
        return 0 if worked else 1
    if len(files) != 1 or len(modes) > 1 or any(m not in ("--check", "--python", "--test") for m in modes):
        print(USAGE)
        return 2
    return run(files[0], modes[0] if modes else "")


def cli():
    """What the installed hn command runs."""
    sys.exit(main(sys.argv[1:]))


if __name__ == "__main__":
    cli()
