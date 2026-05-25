#!/bin/bash
# ───────────────────────────────────────────────────────────────────────────
# Week 7 Project — one-shot setup script
#
# Creates a Python virtual environment and installs ALL dependencies for
# BOTH labs (Vault-AI and Voice-AI-Bot) from the single requirements.txt
# at the project root.
#
# Usage:
#   ./setup.sh         # default, uses pip
#   ./setup.sh uv      # faster, uses the uv package manager (if installed)
# ───────────────────────────────────────────────────────────────────────────
set -e

echo "Setting up Week 7 Project..."

# Default to pip; switch to uv if explicitly requested.
PACKAGE_MANAGER="pip"
if [ "$1" == "uv" ]; then
    PACKAGE_MANAGER="uv"
fi

if [ "$PACKAGE_MANAGER" == "uv" ]; then
    if ! command -v uv >/dev/null 2>&1; then
        echo "Error: uv is not installed. Please install uv or rerun without the 'uv' argument to use pip."
        exit 1
    fi
    echo "Using uv for setup."
    uv venv
    # shellcheck disable=SC1091
    source .venv/bin/activate
    uv pip install -r requirements.txt
else
    echo "Using pip for setup."
    python3 -m venv .venv
    # shellcheck disable=SC1091
    source .venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
fi

echo ""
echo "✅ Setup complete."
echo "   Virtual environment: .venv"
echo ""
echo "Next steps:"
echo "  1. Copy .env.example to .env and fill in your API keys:"
echo "       cp .env.example .env"
echo "  2. Activate the environment in any new terminal:"
echo "       source .venv/bin/activate"
echo "  3. Follow the run_commands.txt inside each lab folder to launch the apps."
