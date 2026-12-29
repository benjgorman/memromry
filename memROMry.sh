#!/bin/bash
# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
# Starts memROMry from KNULLI's Tools menu. Keep it next to the memROMry folder.
cd "$(dirname "$0")" || exit 1

# Put ROM in the menu. This asks KNULLI's own menu, on this handheld, to show the pictures in images/
# for memROMry's entry. It changes no other entry, and keeps any picture that is already set.
show_rom() {
  local entry known kind field
  entry="http://127.0.0.1:1234/systems/tools/games/$(printf %s "$PWD/memROMry.sh" | md5sum | cut -c1-32)"
  known=$(curl -sf -m 3 "$entry") || return
  for kind in thumbnail:thumb image:image marquee:marquee; do
    field=${kind%:*}
    [[ $known == *"\"$field\":"* ]] || curl -s -m 3 -H "Content-Type: image/png" \
      --data-binary "@images/memROMry-${kind#*:}.png" "$entry/media/$field"
  done
}
show_rom > /dev/null 2>&1 &

cd memROMry || exit 1
# -B stops Python saving compiled files to the card; the log goes to memory.
python3 -B -m memromry > /tmp/memromry.log 2>&1
