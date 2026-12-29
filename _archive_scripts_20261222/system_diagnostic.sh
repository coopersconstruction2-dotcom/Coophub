#!/bin/bash
echo "=========================================="
echo "    TERMUX & SYSTEM DIAGNOSTIC CHECK     "
echo "=========================================="
echo "Timestamp: $(date)"
echo ""
echo "--- 1. Environment & Architecture ---"
echo "OS / Kernel: $(uname -a)"
echo "User: $(whoami)"
echo "Current Directory: $(pwd)"
echo ""
echo "--- 2. Core Utilities Check ---"
for cmd in python python3 sqlite3 bash git nano termux-wake-lock nohup; do
    if command -v $cmd >/dev/null 2>&1; then
        echo "[OK] $cmd is installed: $(which $cmd)"
    else
        echo "[MISSING] $cmd is NOT found in PATH"
    fi
done
echo ""
echo "--- 3. Python Environment ---"
if command -v python3 >/dev/null 2>&1; then
    echo "Python Version: $(python3 --version)"
    python3 -m pip list 2>/dev/null | head -n 20
else
    echo "Python3 is not installed."
fi
echo ""
echo "--- 4. Active Background Processes ---"
ps aux | head -n 15
echo ""
echo "=========================================="
echo "         DIAGNOSTIC CHECK COMPLETE        "
echo "=========================================="
