#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/native-audio
k=/var/tmp/tb371fc-sync-1207-build
m="$k/modules/tfa"
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH

printf '%s  %s\n' 7ec2f05c9cd6d421865310fa8b96928b94413b9726dd85fc7472269400ec0420 "$m/tfa98xx.c" | sha256sum -c
work=$(mktemp -d /var/tmp/tb371fc-a17-tfa.XXXXXX)
cp "$m"/*.c "$m"/*.h "$m"/Kbuild "$work/"
python3 - "$work/tfa98xx.c" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
src = p.read_text()
old = "params_format(params) != SNDRV_PCM_FORMAT_S32_LE)\n\t\t\treturn -EPERM;"
new = "params_format(params) != SNDRV_PCM_FORMAT_S16_LE)\n\t\t\treturn -EPERM;"
if src.count(old) != 1:
    raise SystemExit("Expected original TB371FC playback guard")
p.write_text(src.replace(old, new))
PY
diff -u --label a/tfa98xx.c --label b/tfa98xx.c "$m/tfa98xx.c" "$work/tfa98xx.c" > "$d/tfa98xx-match-qs-a17-s16.patch" && { echo 'Expected a change'; exit 1; }
make -j2 -C "$k/src" O="$k/out" M="$work" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules
modinfo "$work/snd-soc-tfa98xx.ko"
install -m 0644 "$work/snd-soc-tfa98xx.ko" "$d/snd-soc-tfa98xx.qs-s16.ko"
sha256sum "$d/snd-soc-tfa98xx.qs-s16.ko"
