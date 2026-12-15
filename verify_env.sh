#!/usr/bin/env bash
set -e

WORKSPACE_DIR="$HOME/ai_architect_workspace/semantic_layer"
VENV_PATH="$WORKSPACE_DIR/.venv"

echo "=== [1/4] Checking Python Environment & Directory Structure ==="
if [ -d "$VENV_PATH" ]; then
    echo "[V] Virtual environment located at: $VENV_PATH"
else
    echo "[!] Creating missing Python workspace directory structure..."
    mkdir -p "$WORKSPACE_DIR"
    python3 -m venv "$VENV_PATH"
fi

source "$VENV_PATH/bin/activate"
echo "[V] Active Python executable: $(which python3)"
echo "[V] Python version: $(python3 --version)"

if [[ -z "${ERP_SANDBOX_DB_PASSWORD:-}" && -f "$WORKSPACE_DIR/.env" ]]; then
    set -a
    source "$WORKSPACE_DIR/.env"
    set +a
fi

echo -e "\n=== [2/4] Validating and Installing Pip Dependencies ==="
pip install --upgrade pip setuptools wheel --quiet

REQUIRED_PKGS=("sqlalchemy" "pyodbc" "vanna" "chromadb")
for pkg in "${REQUIRED_PKGS[@]}"; do
    if python3 -c "import $pkg" &>/dev/null; then
        echo "[V] Package '$pkg' is already installed."
    else
        echo "[*] Package '$pkg' missing. Performing targeted pip installation..."
        pip install "$pkg" --quiet
    fi
done

if python3 -c "import dotenv" &>/dev/null; then
    echo "[V] Package 'python-dotenv' is already installed."
else
    echo "[*] Package 'python-dotenv' missing. Performing targeted pip installation..."
    pip install python-dotenv --quiet
fi

echo -e "\n=== [3/4] Testing MS SQL Server Connectivity via Port 1431 ==="
if command -v sqlcmd &>/dev/null; then
    echo "[V] mssql-tools18 (sqlcmd) is present in system PATH."
else
    if [ -f "/opt/mssql-tools18/bin/sqlcmd" ]; then
        echo "[*] Exposing mssql-tools18 to current PATH environment..."
        export PATH="$PATH:/opt/mssql-tools18/bin"
    else
        echo "[X] Error: mssql-tools18 is not found in expected standard paths."
        exit 1
    fi
fi

echo "[*] Pinging MS SQL Server engine with self-signed certificate trust..."
if [[ -z "${ERP_SANDBOX_DB_PASSWORD:-}" ]]; then
    echo "[X] Set ERP_SANDBOX_DB_PASSWORD in $WORKSPACE_DIR/.env before running this check."
    exit 1
fi

if sqlcmd -S 127.0.0.1,1431 -U sa -P "$ERP_SANDBOX_DB_PASSWORD" -C -Q "SELECT 1;" &>/dev/null; then
    echo "[V] Native database handshake succeeded on Port 1431."
else
    echo "[X] Error: Connection failed. Check service status, port config, or credentials."
    exit 1
fi

echo -e "\n=== [4/4] Verifying Local Ollama Instance & Llama3.2 Footprint ==="
echo "[*] Checking if Ollama daemon is accessible locally on Port 11434..."
if curl -s http://localhost:11434/api/tags &>/dev/null; then
    echo "[V] Local Ollama service is listening on port 11434."
    
    # Updated to scan for the resource-efficient 3B parameter model
    if curl -s http://localhost:11434/api/tags | grep -q "llama3.2:3b"; then
        echo "[V] Model 'llama3.2:3b' is loaded and ready in vector space memory."
    else
        echo "[!] Model 'llama3.2:3b' not found in local catalog. Initiating pull sequence..."
        curl -X POST http://localhost:11434/api/pull -d '{"name": "llama3.2:3b"}'
    fi
else
    echo "[X] Error: Ollama service is offline or unreachable on http://localhost:11434."
    exit 1
fi

echo -e "\n======================================================="
echo "[V] ENVIRONMENT PRE-FLIGHT VERIFICATION COMPLETE."
echo "Your workspace is locked down and ready for active training."
echo "======================================================="
