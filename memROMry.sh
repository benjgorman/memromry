#!/bin/bash
# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
# Starts memROMry from KNULLI's Tools menu. Keep it next to the memROMry folder.
cd "$(dirname "$0")/memROMry" || exit 1
# -B stops Python saving compiled files to the card; the log goes to memory.
python3 -B -m memromry > /tmp/memromry.log 2>&1
