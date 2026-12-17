#!/usr/bin/env bash
set -euo pipefail

project=<HOST-HOME>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution
kernel=/var/tmp/tb371fc-sync-1207-build
capture=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/collab-batch3-inputs
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
stage=$(mktemp -d /var/tmp/tb371fc-batch3-module-build.XXXXXX)
printf 'module_stage=%s\n' "$stage"
mkdir "$stage/patches" "$stage/modules"
git.exe -C "$project" merge-base --is-ancestor b8ad652cc34fa69c8871e4264a6b0cfdd0085760 HEAD

for path in patches/touch/0002-input-nt36523-bound-spi-transfers.patch \
    patches/display/0008-backlight-ktz8866-skip-unchanged-brightness.patch \
    patches/peripherals/0006-usb-typec-ps5169-propagate-i2c-errors.patch; do
    git.exe -C "$project" show "8cca04cc:$path" > "$stage/patches/${path##*/}"
done
touch=drivers/input/touchscreen/nt36523/nt36xxx.c
light=drivers/video/backlight/tb371fc-ktz8866.c
redriver=drivers/usb/typec/mux/ps5169.c
install -D -m 0644 "$kernel/modules/touch/nt36xxx.c" "$stage/$touch"
install -D -m 0644 "$kernel/src/$light" "$stage/$light"
install -D -m 0644 "$kernel/src/$redriver" "$stage/$redriver"
git -C "$stage" apply --check "$stage/patches/"*.patch
git -C "$stage" apply "$stage/patches/"*.patch
python3 - "$stage/$light" <<'PY'
import sys
from pathlib import Path

p = Path(sys.argv[1])
src = p.read_text()
assert src.count('.brightness = 128,') == 1
assert '"panel0-backlight"' in src and 'TB371FC_HW_BL_MAX\t2047U' in src
assert 'TB371FC_BL_MAX\t\t255' in src
p.write_text(src.replace('.brightness = 128,', '.brightness = 102,'))
PY
install -m 0644 -t "$stage/modules" "$stage/$touch" "$stage/$light" "$stage/$redriver" \
    "$kernel/modules/touch/nt36xxx_fw_update.c" "$kernel/modules/touch/nt36xxx.h" \
    "$kernel/modules/touch/nt36xxx_mem_map.h"
cat > "$stage/modules/Kbuild" <<'KBUILD'
obj-m += nt36523_ts.o tb371fc-ktz8866.o ps5169.o
nt36523_ts-y := nt36xxx.o nt36xxx_fw_update.o
KBUILD
nice -n 10 make -j1 -C "$kernel/src" O="$kernel/out" M="$stage/modules" ARCH=arm64 LLVM=1 LLVM_IAS=1 modules

mkdir "$capture/driver-modules-8cca04cc"
for name in nt36523_ts tb371fc-ktz8866 ps5169; do
    ko="$stage/modules/$name.ko"
    modinfo -F vermagic "$ko"
    install -m 0644 "$ko" "$capture/driver-modules-8cca04cc/"
done
cd "$capture/driver-modules-8cca04cc"
sha256sum ./*.ko > SHA256SUMS
sha256sum -c SHA256SUMS
