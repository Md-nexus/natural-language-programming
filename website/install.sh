#!/bin/sh
# Installs High Native for you alone, on Linux or macOS. No sudo is used.
#   curl -fsSL __ADDRESS__/install.sh | sh
set -eu

# Everything is inside main, so a download that is cut off runs nothing.
main() {
    address="${HN_ADDRESS:-__ADDRESS__}"
    version="__VERSION__"
    wheel="highnative-$version-py3-none-any.whl"
    expected="__SHA256__"
    home="${HN_HOME:-$HOME/.high-native}"
    bin="${HN_BIN:-$HOME/.local/bin}"

    python=""
    for name in python3 python; do
        if command -v "$name" >/dev/null 2>&1 && "$name" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
            python="$name"
            break
        fi
    done
    if [ -z "$python" ] && ! command -v uv >/dev/null 2>&1; then
        fail "High Native needs Python 3.10 or newer. Get it from https://www.python.org/downloads/ and run this again."
    fi

    work="$(mktemp -d)"
    trap 'rm -rf "$work"' EXIT
    echo "Downloading High Native $version..."
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$address/downloads/$wheel" -o "$work/$wheel"
    else
        wget -q "$address/downloads/$wheel" -O "$work/$wheel"
    fi
    if command -v sha256sum >/dev/null 2>&1; then
        found="$(sha256sum "$work/$wheel" | cut -d ' ' -f 1)"
    else
        found="$(shasum -a 256 "$work/$wheel" | cut -d ' ' -f 1)"
    fi
    [ "$found" = "$expected" ] || fail "The download is damaged or has been changed, so nothing was installed."

    echo "Installing into $home..."
    mkdir -p "$home" "$bin"
    if command -v uv >/dev/null 2>&1; then
        uv venv --quiet --clear --python ">=3.10" "$home/venv"
        uv pip install --quiet --python "$home/venv/bin/python" "$work/$wheel"
    else
        "$python" -m venv --clear "$home/venv" >/dev/null 2>&1 ||
            fail "Python cannot make its own folder here. On Ubuntu or Debian run: sudo apt install python3-venv"
        "$home/venv/bin/python" -m pip install --quiet "$work/$wheel"
    fi
    ln -sf "$home/venv/bin/hn" "$bin/hn"

    "$bin/hn" --version
    case ":$PATH:" in
        *":$bin:"*) echo "Done. Try: hn --version" ;;
        *) echo "Done. To type just 'hn', add this line to your shell's start-up file, then open a new terminal:"
           echo "    export PATH=\"$bin:\$PATH\"" ;;
    esac
    echo "To run .hn files by double-clicking them: hn --setup"
}

fail() {
    echo "$1" >&2
    exit 1
}

main
