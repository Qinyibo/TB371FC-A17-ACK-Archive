#!/bin/bash
set -e
base=/var/tmp/tb371fc-los23-local-20261128
out=/mnt/d/capture/_extract-agent-e-041042
mkdir -p "$out"
echo "======= 041 vs 042 audit diff ======="
diff -u "$base/local-test-041-ramoops-cdc/ramoops-audit.txt" "$base/local-test-042-ramoops-report/ramoops-audit.txt" || true
echo "======= cmdlines ======="
echo "041:"; cat "$base/local-test-041-ramoops-cdc/payload/cmdline"; echo
echo "042:"; cat "$base/local-test-042-ramoops-report/payload/cmdline"; echo
cp -a "$base/local-test-041-ramoops-cdc/payload/cmdline" "$out/041-cmdline.txt"
cp -a "$base/local-test-042-ramoops-report/payload/cmdline" "$out/042-cmdline.txt"
cp -a "$base/local-test-041-ramoops-cdc/ramoops-audit.txt" "$out/041-ramoops-audit.txt"
cp -a "$base/local-test-042-ramoops-report/ramoops-audit.txt" "$out/042-ramoops-audit.txt"
cp -a "$base/local-test-041-ramoops-cdc/payload/memory-audit.json" "$out/041-memory-audit.json"
if [ -f "$base/local-test-042-ramoops-report/payload/memory-audit.json" ]; then
  cp -a "$base/local-test-042-ramoops-report/payload/memory-audit.json" "$out/042-memory-audit.json"
fi
echo "======= 042 payload ls ======="
ls -la "$base/local-test-042-ramoops-report/payload"
echo "======= grep dts 041 ======="
grep -n -i -E "ramoops|9e40|pstore|persistent_ram|memmap" \
  "$base/local-test-041-ramoops-cdc/ramoops-base.dts" \
  "$base/local-test-041-ramoops-cdc/previous-board.dts" \
  | head -120 | tee "$out/041-dts-ramoops-hits.txt"
echo "======= grep dts 042 ======="
grep -n -i -E "ramoops|9e40|pstore|persistent_ram|memmap" \
  "$base/local-test-042-ramoops-report/ramoops-base.dts" \
  "$base/local-test-042-ramoops-report/previous-board.dts" \
  | head -120 | tee "$out/042-dts-ramoops-hits.txt"
echo "======= find logs for 038-042 ======="
find /var/tmp/tb371fc-los23-local-20261128 /var/tmp /mnt/d/capture /mnt/c/Users/<HOSTUSER>/Documents -maxdepth 4 \
  \( -iname "*test-041*" -o -iname "*test-042*" -o -iname "*041*ramoops*" -o -iname "*042*ramoops*" \) \
  2>/dev/null | head -100 | tee "$out/path-search.txt"
echo "======= list 038 039 040 dirs (no img) ======="
for d in local-test-038-pstore-dryrun local-test-038-ramoops-cdc local-test-039-ramoops-cdc local-test-040-ramoops-cdc local-test-041-ramoops-cdc local-test-042-ramoops-report; do
  echo "---- $d ----"
  ls -la "$base/$d" | awk '!(/img$/ || /Image$/ || /dtb$/ || /dts$/ || /guard$/ || /receive/)' 
done
