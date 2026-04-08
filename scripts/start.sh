#!/bin/bash
set -e

echo "============================================"
echo "  PocketEngineer - Starting Services"
echo "============================================"
echo ""

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Start API server in background
echo "[1/2] Starting API server on port 8000..."
(
    cd "$PROJECT_ROOT/api"
    pip install -e . 2>/dev/null
    uvicorn pocket_engineer_api.main:app --host 0.0.0.0 --port 8000 --reload
) &
API_PID=$!

# Give API a moment to start
sleep 2

# Start UI dev server
echo "[2/2] Starting UI dev server on port 5173..."
(
    cd "$PROJECT_ROOT/ui"
    npm install 2>/dev/null
    npm run dev
) &
UI_PID=$!

echo ""
echo "PocketEngineer is running:"
echo "  API:  http://localhost:8000"
echo "  UI:   http://localhost:5173"
echo "  Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop all services."

# Handle cleanup
cleanup() {
    echo ""
    echo "Stopping services..."
    kill $API_PID 2>/dev/null
    kill $UI_PID 2>/dev/null
    exit 0
}

trap cleanup SIGINT SIGTERM

# Wait for both processes
wait
