#!/bin/sh
# Installs High Native for you alone, on Linux or macOS. No sudo is used.
#   curl -fsSL __ADDRESS__/install.sh | sh
set -eu

# Everything is inside main, so a download that is cut off runs nothing.
main() {
    address="${HN_ADDRESS:-__ADDRESS__}"
    version="__VERSION__"
    wheel="highnative-$version-py3-none-any.whl"
    # The build with Python inside, for 64-bit Linux. Empty if this release has none.
    bundle="highnative-$version-linux-x86_64.tar.gz"
    bundle_sum="__LINUX_SHA256__"
    uv_installer="https://astral.sh/uv/0.14.0/install.sh"
    home="${HN_HOME:-$HOME/.local/lib/high-native}"
    bin="${HN_BIN:-$HOME/.local/bin}"

    work="$(mktemp -d)"
    trap 'rm -rf "$work"' EXIT

    # getconf names the C library only on glibc, so Alpine and macOS take the other route.
    if [ -n "$bundle_sum" ] && [ "$(uname -s)" = Linux ] && [ "$(uname -m)" = x86_64 ] &&
        getconf GNU_LIBC_VERSION >/dev/null 2>&1; then
        fetch "$bundle" "$bundle_sum"
        echo "Installing into $home..."
        tar -xzf "$work/$bundle" -C "$work"
        make_home
        rm -rf "$home/app" "$home/venv" "$home/python" "$home/uv"
        mv "$work/hn" "$home/app"
        program="$home/app/hn"
    else
        with_own_python
    fi

    mkdir -p "$bin"
    ln -sf "$program" "$bin/hn"
    "$bin/hn" --version

    # What an earlier installer put in ~/.high-native.
    if [ -z "${HN_HOME:-}" ] && [ -d "$HOME/.high-native/venv" ]; then
        rm -rf "$HOME/.high-native/venv"
        rmdir "$HOME/.high-native" 2>/dev/null || true
    fi
    case ":$PATH:" in
        *":$bin:"*) echo "Done. Try: hn --version" ;;
        *)
            if [ -n "${HN_NO_PATH:-}" ]; then
                echo "Done. $bin is not on your PATH."
            else
                add_to_path
                echo "Done. Added hn to your PATH. Open a new terminal, then try: hn --version"
            fi
            ;;
    esac
    if [ -n "${HN_NO_SETUP:-}" ]; then
        :
    elif "$bin/hn" --setup >/dev/null 2>&1; then
        echo "Double-clicking a .hn file now runs it. To turn that off: hn --remove-setup"
    else
        echo "Double-clicking could not be set up. Try later with: hn --setup"
    fi
}

fail() {
    echo "$1" >&2
    exit 1
}

# fetch NAME SHA256: downloads into $work and checks it.
fetch() {
    echo "Downloading High Native $version..."
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$address/downloads/$1" -o "$work/$1"
    else
        wget -q "$address/downloads/$1" -O "$work/$1"
    fi
    if command -v sha256sum >/dev/null 2>&1; then
        found="$(sha256sum "$work/$1" | cut -d ' ' -f 1)"
    else
        found="$(shasum -a 256 "$work/$1" | cut -d ' ' -f 1)"
    fi
    [ "$found" = "$2" ] || fail "The download is damaged or has been changed, so nothing was installed."
}

# A hidden folder that only you can open.
make_home() {
    mkdir -p "$home"
    chmod 700 "$home"
}

# For computers without a ready-made build: fetches a private copy of Python into $home, using uv
# (https://docs.astral.sh/uv/). Nothing is installed for the rest of the computer.
with_own_python() {
    fetch "$wheel" "__SHA256__"
    echo "Setting up a private copy of Python in $home..."
    make_home
    rm -rf "$home/app"
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$uv_installer" -o "$work/uv.sh"
    else
        wget -q "$uv_installer" -O "$work/uv.sh"
    fi
    env UV_UNMANAGED_INSTALL="$home/uv" sh "$work/uv.sh" >/dev/null 2>&1 || fail "Could not set up Python. Check your internet connection and run this again."
    export UV_PYTHON_INSTALL_DIR="$home/python" UV_CACHE_DIR="$work/cache" UV_LINK_MODE=copy UV_NO_CONFIG=1
    "$home/uv/uv" venv --quiet --clear --managed-python --python 3.12 "$home/venv"
    "$home/uv/uv" pip install --quiet --python "$home/venv/bin/python" "$work/$wheel"
    program="$home/venv/bin/hn"
}

# Adds $bin to PATH in the start-up files of the shells in use, once.
add_to_path() {
    line="export PATH=\"$bin:\$PATH\"  # High Native"
    zshrc="${ZDOTDIR:-$HOME}/.zshrc"
    case "${SHELL:-}" in */zsh) touch "$zshrc" ;; */bash) touch "$HOME/.bashrc" ;; esac
    touch "$HOME/.profile"
    for file in "$HOME/.profile" "$HOME/.bash_profile" "$HOME/.bashrc" "$zshrc"; do
        if [ -f "$file" ] && ! grep -qF "$line" "$file"; then
            printf '\n%s\n' "$line" >>"$file"
        fi
    done
    if [ -d "$HOME/.config/fish" ]; then
        mkdir -p "$HOME/.config/fish/conf.d"
        printf 'fish_add_path "%s"\n' "$bin" >"$HOME/.config/fish/conf.d/high-native.fish"
    fi
}

main
