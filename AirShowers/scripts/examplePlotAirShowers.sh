#!/bin/bash
# jk 6.9.2024

BASE_DIR="$(cd "$(dirname "$0")/.." && pwd)"

batch=0
draw=1
for i in 30 300 3000 30000 300000 ; do
    python3 "$BASE_DIR/python/run_airsim.py" "$i"
done


