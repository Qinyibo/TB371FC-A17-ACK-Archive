#!/bin/bash
set -e
base=/var/tmp/tb371fc-los23-local-20261128
out=/mnt/d/capture/_extract-agent-e-041042
mkdir -p "$out"
# memory audits
python3 - <<'PY'
import json,pprint
from pathlib import Path
for tag in ("041","042"):
    d = Path("/var/tmp/tb371fc-los23-local-20261128")/("local-test-041-ramoops-cdc" if tag=="041" else "local-test-042-ramoops-report")
    p=d/"payload"/"memory-audit.json"
    print("====", tag, p, "====")
    print(p.read_text())
PY
# dtc
which dtc || true
# try unpack dtb with dtc or fdtdump
for tool in dtc fdtget fdtdump; do command -v $tool && $tool --version 2>/dev/null | head -1; done
# convert
for tag in 041 042; do
  if [ "$tag" = 041 ]; then d=$base/local-test-041-ramoops-cdc; else d=$base/local-test-042-ramoops-report; fi
  if command -v dtc >/dev/null; then
    dtc -I dtb -O dts -o $out/${tag}-board.decompiled.dts $d/ramoops-board.dtb
    dtc -I dtb -O dts -o $out/${tag}-base.decompiled.dts $d/ramoops-base.dtb
  fi
done
if [ -f $out/041-board.decompiled.dts ]; then
  echo "======= 041 board vs base dts diff (names only first) ======="
  diff -u $out/041-base.decompiled.dts $out/041-board.decompiled.dts | head -200
  echo "======= 041 board ramoops/9e40/reserved-memory hits ======="
  grep -n -i -E "ramoops|9e40|pstore|reserved-memory" $out/041-board.decompiled.dts | head -80
  echo "======= 041/042 board dts identical? ======="
  diff -q $out/041-board.decompiled.dts $out/042-board.decompiled.dts || true
fi
# init scripts
echo "======= 041 init grep pstore/ramoops ======="
grep -n -i -E "pstore|ramoops|9e40|sysrq|panic" $base/local-test-041-ramoops-cdc/init || true
echo "======= 042 init grep ======="
grep -n -i -E "pstore|ramoops|9e40|sysrq|panic" $base/local-test-042-ramoops-report/init || true
echo "======= 041 vs 042 init diff ======="
diff -u $base/local-test-041-ramoops-cdc/init $base/local-test-042-ramoops-report/init | head -200
# 038 audit
echo "======= 038 dryrun audit/ls ======="
ls -la $base/local-test-038-pstore-dryrun | awk '!(/img$/||/Image$/||/dtb$/||/dts$/||/guard$/||/receive/)'
echo "======= 038-042 audit file hashes ======="
sha256sum $base/local-test-038-pstore-dryrun/ramoops-audit.txt $base/local-test-038-ramoops-cdc/ramoops-audit.txt $base/local-test-039-ramoops-cdc/ramoops-audit.txt $base/local-test-040-ramoops-cdc/ramoops-audit.txt $base/local-test-041-ramoops-cdc/ramoops-audit.txt $base/local-test-042-ramoops-report/ramoops-audit.txt 2>/dev/null
# looking for actual run logs nearby without scanning huge Documents tree
echo "======= search /var/tmp shallow for cdc/console of 041/042 ======="
find /var/tmp -maxdepth 3 \( -iname "*041*" -o -iname "*042*" -o -iname "*ramoops*log*" -o -iname "*ramoops*cdc*" \) 2>/dev/null | head -80
