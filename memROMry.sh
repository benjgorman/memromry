#!/bin/bash
# Starts memROMry from KNULLI's Tools menu. Keep it next to the memROMry folder.
cd "$(dirname "$0")/memROMry" || exit 1
# -B stops Python saving compiled files to the card; the log goes to memory.
python3 -B -m memromry > /tmp/memromry.log 2>&1
