#!/bin/bash
# NexusMind - Quick Start Script

set -e

echo ""
echo "  🧠 NexusMind - AI Agent Orchestration Platform"
echo ""

# Check Python version
if ! command -v python3 &> /dev/null; then
    echo "  ❌ Python 3 is required but not installed."
    echo "  Please install Python 3.12+ from https://python.org"
    exit 1
fi

PYTHON_VERSION=$(python3 --version 2>&1 | grep -oP '\d+\.\d+')
if (( $(echo "$PYTHON_VERSION < 3.10" | bc -l) )); then
    echo "  ⚠️  Python 3.10+ recommended (found $PYTHON_VERSION)"
fi

# Install dependencies
echo "  📦 Installing dependencies..."
pip install pyyaml>=6.0 --break-system-packages 2>/dev/null || pip install pyyaml>=6.0 2>/dev/null || pip3 install pyyaml>=6.0

# Create data directories
echo "  📁 Creating data directories..."
mkdir -p ~/.nexusmind/data/{sessions,memory,skills,workspace}

# Start server
echo ""
echo "  🚀 Starting NexusMind server..."
echo ""

python3 server.py "$@"
