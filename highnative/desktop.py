"""Makes double-clicking a .hn file run it, on Linux, Windows and macOS."""

import hashlib
import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

LAUNCHER = Path(__file__).resolve().parent / "launch.py"
KIND = "text/x-highnative"
WEBSITE = "text/x-highnative-website"
ICONS = LAUNCHER.parent / "icons"


def _python():
    path = Path(sys.executable)
    # pythonw has no window, so a program could not talk to anyone.
    return str(path.with_name("python.exe") if path.name.lower() == "pythonw.exe" else path)


def _start():
    """The command that runs High Native: the built program itself, or Python with launch.py."""
    return [sys.executable] if getattr(sys, "frozen", False) else [_python(), str(LAUNCHER)]


def _system_env():
    """The built program points LD_LIBRARY_PATH at its own libraries. Other programs must not get that."""
    env = dict(os.environ)
    if getattr(sys, "frozen", False):
        before = env.pop("LD_LIBRARY_PATH_ORIG", None)
        env.pop("LD_LIBRARY_PATH", None)
        if before is not None:
            env["LD_LIBRARY_PATH"] = before
    return env


def _quietly(*command):
    if shutil.which(command[0]):
        subprocess.run(command, check=False, capture_output=True, env=_system_env())


def tell(message):
    """A message box, for when there is no window to print in."""
    if not os.environ.get("HN_NO_BROWSER"):
        _quietly("zenity", "--error", "--no-markup", "--title=High Native", f"--text={message}")


# ---- asking before running a file for the first time -------------------------

WARNING = ("A program can do anything on your computer. Run it only if you trust where it came from.")


def _trusted_list():
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "highnative" / "trusted.txt"


def _mark(path):
    """Changes when the file is moved or edited, so a different program is asked about again."""
    return hashlib.sha256(str(path).encode() + b"\0" + path.read_bytes()).hexdigest()


def trusted(path, ask):
    """True if this file may run. ask() is only called for one not agreed to before."""
    try:
        mark = _mark(path)
    except OSError:
        return True      # nothing to run; running it will say what is wrong
    listed = _trusted_list()
    if os.environ.get("HN_TRUST") or (listed.exists() and mark in listed.read_text().split()):
        return True
    if not ask():
        return False
    listed.parent.mkdir(parents=True, exist_ok=True)
    with listed.open("a") as out:
        out.write(mark + "\n")
    return True


def ask_in_window(path):
    print(f"{path}\n{WARNING}")
    try:
        return input("Type yes to run it: ").strip().lower() == "yes"
    except (EOFError, KeyboardInterrupt):
        return False


def ask_in_box(path):
    """For a website, which has no window. No box to ask with means no."""
    if not shutil.which("zenity"):
        return False
    asked = subprocess.run(["zenity", "--question", "--no-markup", "--default-cancel", "--title=High Native",
                            "--ok-label=Run it", f"--text={path}\n\n{WARNING}"], check=False, capture_output=True,
                           env=_system_env())
    return asked.returncode == 0


# ---- Linux -----------------------------------------------------------------

def _linux_files():
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return data, data / "applications" / "high-native.desktop", data / "mime" / "packages" / "high-native.xml"


def _desktop_word(text):
    for mark in ('\\', '"', '`', '$'):
        text = text.replace(mark, "\\" + mark)
    return '"' + text.replace("\\", "\\\\").replace("%", "%%") + '"'


def _icon_places(data):
    """Where each picture goes, including what an earlier installer left behind."""
    icons = data / "icons"
    places = [(ICONS / "app.png", icons / "hicolor" / "256x256" / "apps" / "high-native.png")]
    theme = ""
    if shutil.which("gsettings"):
        asked = subprocess.run(["gsettings", "get", "org.gnome.desktop.interface", "icon-theme"],
                               check=False, capture_output=True, text=True,
                               env=_system_env())
        theme = asked.stdout.strip().strip("'")
    # GNOME searches the whole active theme before hicolor, so a theme's plain text
    # icon would win. Add a copy to each size folder the theme has.
    folders = [icons / "hicolor" / "scalable" / "mimetypes"]
    for name in sorted({theme, theme.removesuffix("-dark")} - {""}):
        folders += [icons / name / found.parent.name / "mimetypes"
                    for found in Path("/usr/share/icons", name).glob("*/mimetypes")]
    for folder in folders:
        places += [(ICONS / "program.svg", folder / "text-x-highnative.svg"),
                   (ICONS / "website.svg", folder / "text-x-highnative-website.svg")]
    return places


def _linux(remove):
    data, entry, kind = _linux_files()
    for old in (data / "icons").glob("*/*/mimetypes/text-x-high-native.svg"):
        old.unlink()
    for picture, place in _icon_places(data):
        if remove:
            place.unlink(missing_ok=True)
        else:
            place.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(picture, place)
    hidden = entry.with_name("high-native-website.desktop")
    if remove:
        hidden.unlink(missing_ok=True)
        entry.unlink(missing_ok=True)
        kind.unlink(missing_ok=True)
    else:
        entry.parent.mkdir(parents=True, exist_ok=True)
        kind.parent.mkdir(parents=True, exist_ok=True)
        kind.write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                        '<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">\n'
                        f'  <mime-type type="{KIND}">\n    <comment>High Native program</comment>\n'
                        '    <sub-class-of type="text/plain"/>\n    <glob pattern="*.hn"/>\n'
                        '  </mime-type>\n'
                        # Same ending, so the file's words decide: a line starting "page " is a website.
                        f'  <mime-type type="{WEBSITE}">\n    <comment>High Native website</comment>\n'
                        f'    <sub-class-of type="{KIND}"/>\n    <glob pattern="*.hn"/>\n'
                        '    <magic priority="60">\n'
                        '      <match type="string" offset="0" value="page "/>\n'
                        '      <match type="string" offset="0:8192" value="\\npage "/>\n'
                        '    </magic>\n  </mime-type>\n</mime-info>\n', encoding="utf-8")
        entry.write_text("[Desktop Entry]\nType=Application\nName=High Native\n"
                         f"Exec={' '.join(map(_desktop_word, _start()))} --open %f\n"
                         f"Icon=high-native\nTerminal=true\nMimeType={KIND};\nCategories=Development;\n", encoding="utf-8")
        # Websites open in the browser, so they need no terminal.
        hidden.write_text("[Desktop Entry]\nType=Application\nName=High Native website\n"
                          f"Exec={' '.join(map(_desktop_word, _start()))} --open-website %f\n"
                          f"Icon=high-native\nTerminal=false\nNoDisplay=true\nMimeType={WEBSITE};\n",
                          encoding="utf-8")
    _quietly("update-mime-database", str(data / "mime"))
    _quietly("update-desktop-database", str(data / "applications"))
    _quietly("gtk-update-icon-cache", "-f", "-t", str(data / "icons" / "hicolor"))
    if not remove:
        _quietly("xdg-mime", "default", entry.name, KIND)
        _quietly("xdg-mime", "default", hidden.name, WEBSITE)


# ---- Windows ---------------------------------------------------------------

def _windows(remove):
    import ctypes
    import winreg

    classes = r"Software\Classes"
    keys = {
        classes + r"\.hn": "HighNative.File",
        classes + r"\HighNative.File": "High Native program",
        classes + r"\HighNative.File\DefaultIcon": str(ICONS / "file.ico"),
        classes + r"\HighNative.File\shell": "open",
        classes + r"\HighNative.File\shell\open": "Run",
        classes + r"\HighNative.File\shell\open\command": ' '.join(f'"{word}"' for word in _start()) + ' --open "%1"',
    }
    if remove:
        for key in reversed(list(keys)):
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)
            except OSError:
                pass
    else:
        for key, value in keys.items():
            winreg.SetValue(winreg.HKEY_CURRENT_USER, key, winreg.REG_SZ, value)
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)   # tell Explorer


# ---- macOS -----------------------------------------------------------------

def _apple_text(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _mac(remove):
    app = Path.home() / "Applications" / "High Native.app"
    register = ("/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework"
                "/Support/lsregister")
    if app.exists():
        if remove:
            subprocess.run([register, "-u", str(app)], check=False, capture_output=True)
        shutil.rmtree(app)
    if remove:
        return
    app.parent.mkdir(exist_ok=True)
    script = f'''on open theFiles
    repeat with oneFile in theFiles
        set theCommand to {' & " " & '.join(f"quoted form of {_apple_text(word)}" for word in _start())} & " --open " & quoted form of POSIX path of oneFile
        tell application "Terminal"
            activate
            do script theCommand
        end tell
    end repeat
end open
'''
    subprocess.run(["osacompile", "-o", str(app), "-"], input=script, text=True, check=True, capture_output=True)
    plist = app / "Contents" / "Info.plist"
    info = plistlib.loads(plist.read_bytes())
    info["CFBundleIdentifier"] = "org.highnative.launcher"
    info["CFBundleDocumentTypes"] = [{"CFBundleTypeName": "High Native program", "CFBundleTypeExtensions": ["hn"],
                                      "CFBundleTypeRole": "Editor", "LSHandlerRank": "Owner"}]
    resources = app / "Contents" / "Resources"
    shutil.copyfile(ICONS / "app.icns", resources / "applet.icns")
    shutil.copyfile(ICONS / "file.icns", resources / "file.icns")
    info.pop("CFBundleIconName", None)    # it would win over applet.icns
    info["CFBundleIconFile"] = "applet"
    info["CFBundleDocumentTypes"][0]["CFBundleTypeIconFile"] = "file"
    plist.write_bytes(plistlib.dumps(info))
    _quietly("codesign", "--force", "--sign", "-", str(app))
    subprocess.run([register, "-f", str(app)], check=False, capture_output=True)


def setup(remove=False):
    """Returns (worked, what to say)."""
    system = {"win32": _windows, "darwin": _mac}.get(sys.platform, _linux)
    try:
        system(remove)
    except (OSError, subprocess.CalledProcessError) as error:
        return False, f"I couldn't set that up: {error}"
    if remove:
        return True, "Double-clicking .hn files no longer runs them."
    return True, ("Done. Double-click a .hn file to run it. If you move the High Native folder, run this again.\n"
                  "A program can do anything on your computer, so only open ones you trust.")
