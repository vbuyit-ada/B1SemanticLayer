#!/usr/bin/env bash
set -e

WORKSPACE_DIR="$HOME/ai_architect_workspace/semantic_layer"
VENV_PYTHON="$WORKSPACE_DIR/.venv/bin/python3"
VENV_PIP="$WORKSPACE_DIR/.venv/bin/pip"

echo "=== [1/3] Verifying and Purging Environment State ==="
if [ ! -f "$VENV_PYTHON" ]; then
    echo "[X] Error: Virtual environment python not found at $VENV_PYTHON."
    exit 1
fi

echo "[*] Explicitly uninstalling any existing vanna package variants from .venv..."
$VENV_PIP uninstall vanna chromadb ollama -y &>/dev/null || true

echo -e "\n=== [2/3] Executing Forceful Local Package Rebuild ==="
echo "[*] Installing Vanna framework core with explicit components..."
# We pass --no-cache-dir to prevent pip from reusing corrupted wheels cached by the OS
$VENV_PIP install --no-cache-dir "vanna[chromadb,ollama]" requests pandas pyodbc sqlalchemy

echo -e "\n=== [3/3] Running Python Namespace Integrity Check ==="
# Test the explicit import mapping path your pipeline requires
if $VENV_PYTHON -c "from vanna.base import VannaBase; from vanna.chromadb.chromadb_vector import ChromaDB_VectorStore; print('[V] Vanna Framework successfully resolved inside the .venv path!')" 2>/dev/null; then
    echo "======================================================="
    echo "[V] DEPLOYMENT ENVIRONMENT FULLY FIXED AND STABILIZED."
    echo "======================================================="
else
    echo "[X] Namespace verification failed. Let's dump the active site-packages content for analysis:"
    $VENV_PYTHON -c "import sys; print('\n'.join(sys.path))"
    exit 1
fi
