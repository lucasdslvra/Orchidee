#!/usr/bin/env bash
# Installs the prerequisites listed in README.md ("Prérequis"): Git, make, Docker with
# Compose, Node from .nvmrc through nvm, pre-commit through pipx. Then installs the project
# itself (make install). Safe to run again: what is already there is left alone.
# Supported: Fedora, Ubuntu and Debian (WSL 2 included), macOS with Homebrew.
#
# Usage: bash infra/scripts/setup.sh [--check]   (or: make setup)
#   --check  only report what is missing; installs and changes nothing.
set -euo pipefail

# Pinned release tag, never master: the installer is piped into bash (supply-chain safety).
NVM_VERSION="v0.40.3"
PRE_COMMIT_VERSION="4.7.0"

CHECK_ONLY=0
case "${1:-}" in
  "") ;;
  --check) CHECK_ONLY=1 ;;
  *) echo "Usage: bash infra/scripts/setup.sh [--check]"; exit 2 ;;
esac

if [ "$(id -u)" -eq 0 ]; then
  echo "Run this script as your own user, not with sudo: nvm, Node and pre-commit are per user."
  echo "It calls sudo itself when a system package is needed."
  exit 1
fi

cd "$(dirname "${BASH_SOURCE[0]}")/../.."
NODE_VERSION="$(tr -d '[:space:]' < .nvmrc)"

todo=()     # what is still missing or must be done by hand; printed at the end
warnings=() # advice that does not block the installation

step() { printf '\n== %s\n' "$*"; }
ok() { printf '   ok  %s\n' "$*"; }
has() { command -v "$1" > /dev/null 2>&1; }

# Returns 0 when the script may fix "$1". In --check mode, records it as missing instead.
will_fix() {
  if [ "$CHECK_ONLY" -eq 1 ]; then
    todo+=("missing: $1")
    return 1
  fi
}

summary() {
  step "Summary"
  if [ "${#warnings[@]}" -gt 0 ]; then
    for item in "${warnings[@]}"; do echo "   warning: $item"; done
  fi
  if [ "${#todo[@]}" -eq 0 ]; then
    if [ "$CHECK_ONLY" -eq 1 ]; then
      echo "   Everything is installed."
    else
      echo "   Done. Open a new terminal (nvm and PATH changes), run 'nvm use' there, then 'make dev'."
    fi
    exit 0
  fi
  echo "   Still to do:"
  for item in "${todo[@]}"; do echo "   - $item"; done
  [ "$CHECK_ONLY" -eq 1 ] || echo "   Then run this script again."
  exit 1
}

# --- Platform ------------------------------------------------------------------------------

PLATFORM="" # fedora, debian or macos
OS_ID=""
DEBIAN_REPO="" # "<ubuntu|debian> <codename>", for the Docker apt repository
IS_WSL=0
case "$(uname -s)" in
  Darwin) PLATFORM=macos ;;
  Linux)
    OS_ID="$(. /etc/os-release && echo "${ID:-}")"
    case " $(. /etc/os-release && echo "${ID:-} ${ID_LIKE:-}") " in
      *" fedora "*) PLATFORM=fedora ;;
      *" debian "* | *" ubuntu "*) PLATFORM=debian ;;
    esac
    # Ubuntu derivatives (Mint, Pop!_OS…) use the Ubuntu repository of their base release.
    DEBIAN_REPO="$(. /etc/os-release && if [ -n "${UBUNTU_CODENAME:-}" ]; then
      echo "ubuntu $UBUNTU_CODENAME"
    elif [ "${ID:-}" = debian ]; then echo "debian ${VERSION_CODENAME:-}"; fi)"
    if grep -qi microsoft /proc/version 2> /dev/null; then IS_WSL=1; fi
    ;;
esac
if [ -z "$PLATFORM" ]; then
  echo "Unsupported system: install the prerequisites by hand (README.md, \"Prérequis\")."
  exit 1
fi

apt_updated=0
install_packages() {
  case "$PLATFORM" in
    fedora) sudo dnf install -y "$@" ;;
    debian)
      if [ "$apt_updated" -eq 0 ]; then
        sudo apt-get update
        apt_updated=1
      fi
      sudo apt-get install -y "$@"
      ;;
    macos) brew install "$@" ;;
  esac
}

# --- System tools --------------------------------------------------------------------------

step "System tools (git, make, curl, pipx)"
if [ "$PLATFORM" = macos ]; then
  # git and make come with the Xcode command line tools; pipx comes from Homebrew.
  if ! xcode-select -p > /dev/null 2>&1 && will_fix "Xcode command line tools (git, make)"; then
    xcode-select --install || true
    todo+=("finish installing the Xcode command line tools in the window that opened")
  fi
  # Homebrew may be installed but missing from this shell's PATH (Apple silicon: /opt/homebrew).
  for brew_bin in /opt/homebrew/bin/brew /usr/local/bin/brew; do
    if ! has brew && [ -x "$brew_bin" ]; then eval "$("$brew_bin" shellenv)"; fi
  done
  has brew || todo+=("install Homebrew: https://brew.sh")
  [ "${#todo[@]}" -eq 0 ] || summary
fi

packages=()
for tool in git make curl pipx; do
  if has "$tool"; then ok "$tool"; else packages+=("$tool"); fi
done
if [ "${#packages[@]}" -gt 0 ] && will_fix "${packages[*]}"; then
  install_packages "${packages[@]}"
fi

# --- pre-commit ----------------------------------------------------------------------------

step "pre-commit $PRE_COMMIT_VERSION (pipx)"
# pipx installs commands there; 'pipx ensurepath' adds it to the PATH of new terminals.
export PATH="$HOME/.local/bin:$PATH"
current="$(pre-commit --version 2> /dev/null | awk '{print $2}' || true)"
if [ "$current" = "$PRE_COMMIT_VERSION" ]; then
  ok "pre-commit $current"
elif will_fix "pre-commit $PRE_COMMIT_VERSION${current:+ (found $current)}"; then
  pipx install --force "pre-commit==$PRE_COMMIT_VERSION"
  pipx ensurepath > /dev/null
fi

# --- Node ----------------------------------------------------------------------------------

step "Node $NODE_VERSION (nvm)"
export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
if [ -s "$NVM_DIR/nvm.sh" ]; then
  ok "nvm in $NVM_DIR"
elif will_fix "nvm"; then
  mkdir -p "$NVM_DIR"
  # PROFILE=/dev/null: the shell startup file is handled below, for the user's own shell.
  curl -fsSL "https://raw.githubusercontent.com/nvm-sh/nvm/$NVM_VERSION/install.sh" |
    PROFILE=/dev/null bash
fi

# New terminals must load nvm. Its installer writes to the startup file of the shell it runs
# from, so nvm installed from bash is missing in zsh (the system Node is used instead).
case "${SHELL##*/}" in
  zsh) shell_rc="$HOME/.zshrc" ;;
  bash) if [ "$PLATFORM" = macos ]; then shell_rc="$HOME/.bash_profile"; else shell_rc="$HOME/.bashrc"; fi ;;
  *) shell_rc="" ;;
esac
if [ -z "$shell_rc" ]; then
  warnings+=("unknown shell ${SHELL:-}: load $NVM_DIR/nvm.sh in its startup file yourself")
elif grep -qs 'nvm.sh' "$shell_rc"; then
  ok "nvm loaded by $shell_rc"
elif will_fix "nvm loading in $shell_rc"; then
  # shellcheck disable=SC2016 # $NVM_DIR must stay literal: the startup file expands it.
  printf '\n# nvm (Node version manager), added by infra/scripts/setup.sh\nexport NVM_DIR="%s"\n[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"\n' \
    "$NVM_DIR" >> "$shell_rc"
  ok "nvm added to $shell_rc"
fi

if [ -s "$NVM_DIR/nvm.sh" ]; then
  # nvm is not written for 'set -eu': relax both while it runs.
  set +eu
  # shellcheck source=/dev/null # installed at run time, outside the repository
  . "$NVM_DIR/nvm.sh" --no-use
  if [ "$(nvm version "$NODE_VERSION")" = "v$NODE_VERSION" ]; then
    nvm use --silent "$NODE_VERSION"
    ok "node $(node --version)"
  elif will_fix "Node $NODE_VERSION"; then
    if ! nvm install "$NODE_VERSION"; then
      echo "nvm could not install Node $NODE_VERSION."
      exit 1
    fi
  fi
  set -eu
fi

# --- Docker --------------------------------------------------------------------------------

step "Docker and Compose"
docker_ok() { docker info > /dev/null 2>&1; }

# Official Docker repositories, as in README.md: distribution packages lack Compose v2 or lag.
install_docker_engine() {
  local repo_os codename
  if [ "$OS_ID" = fedora ]; then
    sudo curl -fsSL -o /etc/yum.repos.d/docker-ce.repo \
      https://download.docker.com/linux/fedora/docker-ce.repo
  elif [ "$PLATFORM" = debian ] && [ -n "$DEBIAN_REPO" ]; then
    read -r repo_os codename <<< "$DEBIAN_REPO"
    install_packages ca-certificates curl
    sudo install -m 0755 -d /etc/apt/keyrings
    sudo curl -fsSL "https://download.docker.com/linux/$repo_os/gpg" -o /etc/apt/keyrings/docker.asc
    sudo chmod a+r /etc/apt/keyrings/docker.asc
    echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/$repo_os $codename stable" |
      sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
    apt_updated=0
  else
    todo+=("install Docker Engine and its Compose plugin: https://docs.docker.com/engine/install/")
    return
  fi
  install_packages docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  sudo systemctl enable --now docker
}

# Starts an installed but stopped Docker: Docker Desktop (macOS, Linux) or the system service.
start_docker() {
  if [ "$PLATFORM" = macos ]; then
    open -a Docker 2> /dev/null || return 0
    echo "   Starting Docker Desktop…"
    for _ in $(seq 45); do
      docker_ok && break
      sleep 2
    done
  elif has systemctl && systemctl --user cat docker-desktop > /dev/null 2>&1; then
    echo "   Starting Docker Desktop…"
    systemctl --user start docker-desktop
    for _ in $(seq 45); do
      docker --context desktop-linux info > /dev/null 2>&1 && break
      sleep 2
    done
    # Docker Desktop answers on its own context, which may not be the current one.
    if ! docker_ok && docker --context desktop-linux info > /dev/null 2>&1; then
      docker context use desktop-linux > /dev/null
    fi
  elif has systemctl && systemctl cat docker.service > /dev/null 2>&1; then
    sudo systemctl enable --now docker
  fi
}

DOCKER_READY=0
if ! has docker; then
  if [ "$PLATFORM" = macos ] || [ "$IS_WSL" -eq 1 ]; then
    hint=""
    [ "$IS_WSL" -eq 0 ] || hint=", with the WSL integration enabled for this distribution"
    todo+=("install and start Docker Desktop (https://docs.docker.com/desktop/)$hint")
  elif will_fix "Docker Engine"; then
    install_docker_engine
  fi
fi

if has docker; then
  if docker compose version > /dev/null 2>&1; then
    ok "$(docker compose version)"
  else
    todo+=("Docker Compose plugin missing: https://docs.docker.com/compose/install/")
  fi
  if ! docker_ok && [ "$CHECK_ONLY" -eq 0 ]; then start_docker; fi
  if docker_ok; then
    DOCKER_READY=1
    ok "Docker daemon running"
  elif docker info 2>&1 | grep -qi 'permission denied'; then
    if will_fix "membership of the docker group"; then
      sudo usermod -aG docker "$USER"
      todo+=("log out and back in (new docker group), then run 'make install'")
    fi
  else
    todo+=("start Docker (Docker Desktop, or 'sudo systemctl start docker')")
  fi
fi

# --- Project -------------------------------------------------------------------------------

step "Project"
if [ "$IS_WSL" -eq 1 ]; then
  case "$PWD" in
    /mnt/*) warnings+=("clone the repository in the Linux file system (~/…), not in /mnt: auto-reload and speed depend on it") ;;
  esac
fi

if [ -f .env ]; then
  ok ".env"
elif will_fix ".env"; then
  cp .env.example .env
  ok ".env created from .env.example"
fi

if [ "$CHECK_ONLY" -eq 1 ]; then
  [ -d frontend/node_modules ] || todo+=("missing: front-end dependencies (make install)")
  if ! has git || ! grep -qs 'pre-commit' "$(git rev-parse --git-path hooks/pre-commit)"; then
    todo+=("missing: Git hooks (make install)")
  fi
elif [ "${#todo[@]}" -eq 0 ] && [ "$DOCKER_READY" -eq 1 ]; then
  make install
else
  todo+=("run 'make install' once the above is done")
fi

summary
