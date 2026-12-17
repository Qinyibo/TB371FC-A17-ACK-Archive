#!/bin/bash
set -eu
DIR=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/offline/wt-review/research/hardware-vibrator/PATCHSET
cd "$DIR"
rm -f /tmp/tb371fc-haptics-syntax.dtb
if dtc -@ -I dts -O dtb -o /tmp/tb371fc-haptics-syntax.dtb dtc-syntax-wrapper.dts > dtc-syntax-check.log 2>&1; then
  echo DTC_OK
  ls -l /tmp/tb371fc-haptics-syntax.dtb >> dtc-syntax-check.log
  cat dtc-syntax-check.log
else
  echo DTC_FAIL
  cat dtc-syntax-check.log
  exit 1
fi
