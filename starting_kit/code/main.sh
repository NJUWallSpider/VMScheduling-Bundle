#!/bin/bash
set -e

if command -v python3 >/dev/null 2>&1; then
    python3 code/main.py
else
    python code/main.py
fi
