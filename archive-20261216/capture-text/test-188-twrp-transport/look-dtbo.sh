#!/bin/bash
set -euo pipefail
w=/var/tmp/tb371fc-183-fdt-compare.gYXLHF/original
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
od -An -tx1 -N48 "$w/recovery_dtbo"
python3 -B "$repo/scripts/inspect-dtbo.py" --help
