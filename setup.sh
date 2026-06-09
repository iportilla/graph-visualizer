#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# setup.sh — Bootstrap the Graph Visualizer on any compute env
#
# Supports:
#   macOS (Homebrew)
#   Ubuntu / Debian
#   RHEL / CentOS / Fedora / Amazon Linux
#   Alpine Linux
#   Windows (Git Bash / WSL — see note at bottom)
#
# Usage:
#   chmod +x setup.sh && ./setup.sh          # create venv + check deps
#   ./setup.sh --dev                         # also install dev extras
#   ./setup.sh --run                         # setup + launch app
#   ./setup.sh --dev --run                   # setup dev + launch app
# ─────────────────────────────────────────────────────────────
set -euo pipefail

# ── Colour helpers ────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; BOLD='\033[1m'; RESET='\033[0m'
info()    { echo -e "${CYAN}[•]${RESET} $*"; }
success() { echo -e "${GREEN}[✓]${RESET} $*"; }
warn()    { echo -e "${YELLOW}[!]${RESET} $*"; }
error()   { echo -e "${RED}[✗]${RESET} $*" >&2; exit 1; }

# ── Parse flags ───────────────────────────────────────────────
INSTALL_DEV=false
RUN_APP=false
for arg in "$@"; do
    case $arg in
        --dev) INSTALL_DEV=true ;;
        --run) RUN_APP=true ;;
        -h|--help)
            echo "Usage: $0 [--dev] [--run]"
            echo "  --dev   Install optional dev/quality tools (black, flake8, mypy, pytest)"
            echo "  --run   Launch the app after setup"
            exit 0 ;;
        *) warn "Unknown flag: $arg" ;;
    esac
done

echo ""
echo -e "${BOLD}╔══════════════════════════════════════════════╗${RESET}"
echo -e "${BOLD}║      Graph Visualizer — Environment Setup    ║${RESET}"
echo -e "${BOLD}╚══════════════════════════════════════════════╝${RESET}"
echo ""

# ── Detect OS ─────────────────────────────────────────────────
OS="unknown"
if [[ "$OSTYPE" == "darwin"* ]]; then
    OS="macos"
elif [[ -f /etc/alpine-release ]]; then
    OS="alpine"
elif [[ -f /etc/debian_version ]]; then
    OS="debian"
elif [[ -f /etc/redhat-release ]] || [[ -f /etc/fedora-release ]]; then
    OS="rhel"
elif grep -qi "amazon linux" /etc/os-release 2>/dev/null; then
    OS="amazon"
fi
info "Detected OS: ${BOLD}${OS}${RESET}"

# ── Ensure Python 3.8+ is available ──────────────────────────
MIN_MAJOR=3; MIN_MINOR=8
PYTHON=""
for cmd in python3.11 python3.10 python3.9 python3.8 python3 python; do
    if command -v "$cmd" &>/dev/null; then
        version=$("$cmd" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
        major=${version%%.*}; minor=${version##*.}
        if (( major >= MIN_MAJOR && minor >= MIN_MINOR )); then
            PYTHON="$cmd"
            break
        fi
    fi
done

if [[ -z "$PYTHON" ]]; then
    warn "Python ${MIN_MAJOR}.${MIN_MINOR}+ not found — attempting to install..."
    case $OS in
        macos)
            if command -v brew &>/dev/null; then
                brew install python@3.11
                PYTHON="python3.11"
            else
                error "Homebrew not found. Install from https://brew.sh then re-run."
            fi ;;
        debian)
            sudo apt-get update -qq
            sudo apt-get install -y python3.11 python3.11-venv python3-pip ;;
        rhel|amazon)
            sudo dnf install -y python3.11 python3.11-pip 2>/dev/null \
                || sudo yum install -y python3 python3-pip
            PYTHON="python3" ;;
        alpine)
            sudo apk add --no-cache python3 py3-pip
            PYTHON="python3" ;;
        *) error "Cannot auto-install Python on OS '${OS}'. Install Python ${MIN_MAJOR}.${MIN_MINOR}+ manually." ;;
    esac
fi

PY_VERSION=$("$PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")')
success "Python ${PY_VERSION}  →  $(command -v $PYTHON)"

# ── Install system Tkinter library ───────────────────────────
info "Checking Tkinter system library..."
if "$PYTHON" -c "import tkinter" 2>/dev/null; then
    success "Tkinter is available"
else
    warn "Tkinter not found — installing system package..."
    case $OS in
        macos)
            PY_MINOR=$("$PYTHON" -c 'import sys; print(sys.version_info.minor)')
            if command -v brew &>/dev/null; then
                brew install python-tk@3.${PY_MINOR} || brew install python-tk
            else
                error "Install tkinter via: brew install python-tk@3.${PY_MINOR}"
            fi ;;
        debian)
            sudo apt-get install -y python3-tk ;;
        rhel|amazon)
            sudo dnf install -y python3-tkinter 2>/dev/null \
                || sudo yum install -y tkinter ;;
        alpine)
            sudo apk add --no-cache py3-tkinter tk-dev ;;
        *)
            error "Cannot auto-install Tkinter on OS '${OS}'.\n  Ubuntu/Debian : sudo apt-get install python3-tk\n  RHEL/CentOS  : sudo dnf install python3-tkinter" ;;
    esac

    # Re-check
    "$PYTHON" -c "import tkinter" \
        || error "Tkinter still unavailable after install attempt. Check system package manager."
    success "Tkinter installed successfully"
fi

# ── Create virtual environment ────────────────────────────────
VENV_DIR=".venv"
if [[ -d "$VENV_DIR" ]]; then
    info "Virtual environment already exists at ./${VENV_DIR}"
else
    info "Creating virtual environment at ./${VENV_DIR} ..."
    "$PYTHON" -m venv "$VENV_DIR" --prompt "graph-visualizer"
    success "Virtual environment created"
fi

# Activate
# shellcheck source=/dev/null
source "${VENV_DIR}/bin/activate"
success "Activated venv  →  $(which python)"

# ── Upgrade pip inside venv ───────────────────────────────────
info "Upgrading pip..."
python -m pip install --upgrade pip --quiet
success "pip $(pip --version | awk '{print $2}')"

# ── Install requirements ──────────────────────────────────────
info "Installing requirements.txt ..."
pip install -r requirements.txt --quiet
success "Requirements installed"

# ── Install dev extras (optional) ────────────────────────────
if [[ "$INSTALL_DEV" == "true" ]]; then
    info "Installing dev extras..."
    pip install black flake8 mypy pytest pyinstaller --quiet
    success "Dev tools installed  (black, flake8, mypy, pytest, pyinstaller)"
fi

# ── Verify final import ───────────────────────────────────────
info "Verifying application imports..."
python -c "import tkinter, math, json, random, colorsys, time; print('all ok')" \
    || error "Import check failed — see above for details."
success "All imports verified"

# ── Print activation instructions ────────────────────────────
echo ""
echo -e "${BOLD}═══════════════════════════════════════════════${RESET}"
echo -e "${GREEN}${BOLD}  Setup complete!${RESET}"
echo -e "${BOLD}═══════════════════════════════════════════════${RESET}"
echo ""
echo -e "  Activate the venv anytime with:"
echo -e "  ${CYAN}source .venv/bin/activate${RESET}"
echo ""
echo -e "  Run the app:"
echo -e "  ${CYAN}python graph_visualizer.py${RESET}"
echo ""
echo -e "  Or use the Makefile:"
echo -e "  ${CYAN}make run${RESET}"
echo ""

# ── Optionally launch app ─────────────────────────────────────
if [[ "$RUN_APP" == "true" ]]; then
    info "Launching Graph Visualizer..."
    python graph_visualizer.py
fi
