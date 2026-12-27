#!/usr/bin/env bash
# Install Sheru, a coding agent, as the `sheru` command.
#
#   curl -fsSL https://raw.githubusercontent.com/navacron/sheru/main/install.sh | bash
#
# Or read it first, then run it:
#
#   curl -fsSL -o install.sh https://raw.githubusercontent.com/navacron/sheru/main/install.sh
#   less install.sh && bash install.sh
#
# What it does: installs uv if it is missing (Astral's own installer, a pinned version), then
# `uv tool install` Sheru from this repository's latest version tag, with a Python that uv
# manages. It never uses sudo, never touches the system Python, never asks for keys and never
# calls a model. Running it again upgrades. Your settings, keys and sessions are kept.
#
# Settings, all optional:
#   SHERU_VERSION=v0.1.0   install this tag, branch or commit instead of the latest tag
#   SHERU_REPO=URL         install from another copy of the repository (used by the tests)
#
# Uninstall: uv tool uninstall sheru-cli  (keeps ~/.config/sheru and ~/.local/share/sheru)
set -euo pipefail

REPO=${SHERU_REPO:-https://github.com/navacron/sheru}
UV_VERSION=0.14.0    # the uv this installer was tested with, if uv must be installed
PYTHON=3.12
PACKAGE=sheru-cli
INSTALLED_UV=no

say() { printf '%s\n' "$*"; }
fail() {
  printf 'sheru install: %s\n' "$*" >&2
  exit 1
}

check_system() {
  local system
  system=$(uname -s)
  case "$system" in
    Darwin) say "System: macOS ($(uname -m))" ;;
    Linux)
      if grep -qi microsoft /proc/version 2>/dev/null; then
        say "System: Linux under WSL ($(uname -m))"
      else
        say "System: Linux ($(uname -m))"
      fi
      ;;
    MINGW* | MSYS* | CYGWIN*)
      fail "native Windows is not supported yet. Install WSL 2 (wsl --install in PowerShell), then run this installer inside the Linux shell."
      ;;
    *) fail "this system ($system) is not supported. Sheru runs on macOS, Linux and WSL." ;;
  esac
}

need() {
  command -v "$1" >/dev/null 2>&1 || fail "$1 is needed but not installed. $2"
}

find_uv() {
  if command -v uv >/dev/null 2>&1; then
    say "uv: $(uv --version)"
    return
  fi
  say "uv is not installed. Installing uv $UV_VERSION with Astral's installer..."
  curl -LsSf "https://astral.sh/uv/$UV_VERSION/install.sh" | sh ||
    fail "uv could not be installed. See https://docs.astral.sh/uv/getting-started/installation/"
  # The installer changes your shell's startup files for new terminals, not this one.
  PATH="${UV_INSTALL_DIR:-${XDG_BIN_HOME:-$HOME/.local/bin}}:$PATH"
  export PATH
  INSTALLED_UV=yes
  command -v uv >/dev/null 2>&1 || fail "uv was installed but cannot be found. Open a new terminal and run this installer again."
  say "uv: $(uv --version)"
}

# The newest version tag, such as v0.1.0, ignoring pre-releases such as v0.2.0-rc1.
latest_tag() {
  git ls-remote --tags --refs "$REPO" 'v*' 2>/dev/null |
    sed 's|.*refs/tags/||' |
    grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' |
    sed 's/^v//' |
    sort -t. -k1,1n -k2,2n -k3,3n |
    tail -n 1 |
    sed 's/^/v/' || true
}

choose_version() {
  if [ -n "${SHERU_VERSION:-}" ]; then
    VERSION=$SHERU_VERSION
    return
  fi
  git ls-remote "$REPO" HEAD >/dev/null 2>&1 ||
    fail "cannot reach $REPO. Check your network connection, then try again."
  VERSION=$(latest_tag)
  if [ -z "$VERSION" ]; then
    VERSION=main
    say "No release is tagged yet, so this installs the main branch."
  fi
}

# Refuse to replace a `sheru` command that some other program installed.
check_collision() {
  local existing tool_bin tools
  existing=$(command -v sheru 2>/dev/null || true)
  [ -z "$existing" ] && return
  tool_bin=$(uv tool dir --bin)
  tools=$(uv tool list 2>/dev/null || true)
  if [ "$(dirname "$existing")" = "$tool_bin" ] && grep -q "^$PACKAGE " <<<"$tools"; then
    say "Sheru is already installed; this replaces it."
    return
  fi
  fail "a different sheru command is already at $existing. Remove it or put it later on your PATH, then run this installer again."
}

install_sheru() {
  say "Installing Sheru $VERSION from $REPO..."
  uv tool install --quiet --force --python "$PYTHON" \
    "$PACKAGE @ git+$REPO@$VERSION#subdirectory=packages/$PACKAGE" ||
    fail "uv could not install Sheru $VERSION. If the version is wrong, check the tags at $REPO/tags."
}

report() {
  local tool_bin installed
  tool_bin=$(uv tool dir --bin)
  installed=$("$tool_bin/sheru" --version) || fail "Sheru was installed but does not run: $tool_bin/sheru --version failed."
  say ""
  say "Installed $installed at $tool_bin/sheru"
  if [ "$INSTALLED_UV" = yes ]; then
    say ""
    say "uv added itself to your shell's startup files. Open a new terminal to use sheru and uv."
  fi
  case ":$PATH:" in
    *":$tool_bin:"*) ;;
    *)
      say ""
      say "$tool_bin is not on your PATH yet. Run this once, then open a new terminal:"
      say "  uv tool update-shell"
      ;;
  esac
  say ""
  say "Next:"
  say "  sheru           in the folder of a project: the first time it asks for a model"
  say "                  (a local server, OpenRouter, Anthropic or OpenAI), then chats."
  say "                  /setup in a chat changes the model or the advisor."
  say "  sheru doctor    check that the model can run an agent"
  say ""
  say "Upgrade: run this installer again. Uninstall: uv tool uninstall $PACKAGE"
}

main() {
  check_system
  need curl "Install curl with your system's package manager."
  need git "On macOS, run: xcode-select --install. On Linux, install git with your package manager."
  find_uv
  choose_version
  check_collision
  install_sheru
  report
}

# The tests read the functions without running the installer.
[ "${SHERU_INSTALL_SOURCED:-}" = 1 ] || main "$@"
