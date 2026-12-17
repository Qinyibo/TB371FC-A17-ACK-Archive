#!/bin/bash
set -e
out=/mnt/d/capture/_extract-agent-e-src
mkdir -p "$out"
# runtime logs - bounded search
echo "======= bounded log search ======="
for root in \
  /var/tmp/tb371fc-los23-local-20261128 \
  /var/tmp \
  /mnt/d/capture \
  /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28 \
  /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-29 \
  /mnt/d/TB371FC-work \
  /mnt/d/tb371fc-offline-handoff-2026-11-29 \
  /mnt/d/CodexBackups
 do
  [ -d "$root" ] || { echo "missing $root"; continue; }
  echo "---- $root ----"
  find "$root" -maxdepth 4 \( -iname "*test-041*" -o -iname "*test-042*" -o -iname "*041*cdc*" -o -iname "*042*report*" -o -iname "*ramoops*console*" -o -iname "*PSTORE_RECORD*" \) 2>/dev/null | head -40
done
# also grep docs in repo checkout and continue scripts
echo "======= docs/scripts mentioning test-041 ======="
for root in /mnt/d/TB371FC-Kernel-Evolution /mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28; do
  [ -d "$root" ] || continue
  grep -R -l -E "test-041|local-test-041|TEST-041" "$root" --include='*.md' --include='*.txt' --include='*.sh' --include='*.py' 2>/dev/null | head -30
done
# kernel source
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
echo "======= kernel src exists ======="
ls -ld "$src"
echo "======= ramoops/pstore files ======="
find "$src" -iname '*ramoops*' -o -iname '*pstore_ram*' -o -path '*/fs/pstore/*' | head -80 | tee "$out/pstore-files.txt"
echo "======= defconfig / tb371fc config PSTORE ======="
find "$src" \( -iname '*tb371fc*' -o -iname '*defconfig*' -o -iname '*gki*fragment*' \) | head -80
# copy key source excerpts later
