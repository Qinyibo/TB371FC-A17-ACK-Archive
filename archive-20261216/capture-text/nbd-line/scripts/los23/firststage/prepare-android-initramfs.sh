#!/usr/bin/env bash
set -euo pipefail
base=/hy-tmp/tb371fc-migration
old=$base/runs/tianma-device01-73193d6
run=$base/runs/android16-firststage-device01-73193d6
out=$run/stage2-test-005
mkdir -p "$out/system-root/system/bin"
cd "$out"
compile=(aarch64-linux-gnu-gcc-12 -static -s -O2 -Wall -Wextra -Werror)
"${compile[@]}" "$run/tools-test-005/firststage-guard.c" -o guard
"${compile[@]}" "$run/tools-test-005/firststage-observer.c" -o system-root/system/bin/init
mkdir -p system-root/{dev,proc,sys,mnt,metadata,debug_ramdisk,second_stage_resources}
printf 'TB371FC-ANDROID16-FIRST-STAGE-FIXTURE\n' > system-root/tb371fc-system-fixture
policy="$run/vendor-b-audit/policy/vendor-b-policy.bin"
printf '%s  %s\n' d6202533436daf5c474a42bede7b1aadb0d16022f477b7fa4ee96ab61eb20a97 "$policy" | sha256sum -c -
cp "$policy" system-root/tb371fc-los23-vendor-b.policy
truncate -s 12M fixture.ext4
mke2fs -q -F -t ext4 -L TB371FC_TEST -U fc371fc0-0016-4000-8000-000000000001 -d system-root fixture.ext4
# Preserve the AOSP static executable as extracted, and reuse the proven USB setup.
cp "$run/inputs/sdk/init" android-init
cp "$run/tools-test-005/fstab.tb371fc" fstab.tb371fc
cp "$base/tool-cache/noble-arm64-r108/sysroot/usr/bin/busybox" busybox
cp "$old/linux/tb371fc-reboot" reboot-helper
cp "$old/project/scripts/tb371fc-linux618-autoreturn.sh" autoreturn
cp "$old/project/scripts/tb371fc-linux618-modules.sh" modules
python3 - "$old/project/scripts/tb371fc-linux618-diagnostic-init.sh" "$run/tools-test-005/start-android-probe.sh" <<'PY'
from pathlib import Path
import sys
original, tail = map(Path, sys.argv[1:])
source = original.read_text()
start = source.index('report()\n')
end = source.index("log 'entered initramfs'", start)
source = source[:start] + source[end:]
start = source.index('if [ -r "$autoreturn" ]; then\n    start_autoreturn')
end = source.index('"$bb" mount -t configfs', start)
source = source[:start] + source[end:]
marker = 'while :; do\n    if read -r state < "$udc/state"'
assert source.count(marker) == 1
head = source[:source.index(marker)]
location = head.index('remaining=30\n')
probe = tail.read_text()
check, rest = probe.split('while :; do\n', 1)
head = head[:location] + check + head[location:]
Path('init').write_text(head + 'while :; do\n' + rest)
PY
bash -n init
cat > files <<'LIST'
dir /bin 0755 0 0
dir /dev 0755 0 0
dir /proc 0755 0 0
dir /sys 0755 0 0
dir /system 0755 0 0
dir /mnt 0755 0 0
dir /metadata 0755 0 0
dir /debug_ramdisk 0755 0 0
dir /second_stage_resources 0755 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/kmsg 0600 0 0 c 1 11
nod /dev/null 0666 0 0 c 1 3
file /init init 0755 0 0
file /android-init android-init 0755 0 0
file /bin/busybox busybox 0755 0 0
file /bin/tb371fc-reboot reboot-helper 0755 0 0
file /bin/tb371fc-autoreturn autoreturn 0644 0 0
file /bin/tb371fc-modules modules 0644 0 0
file /bin/tb371fc-android-guard guard 0755 0 0
file /tb371fc-system.ext4 fixture.ext4 0444 0 0
file /fstab.tb371fc fstab.tb371fc 0444 0 0
LIST
"$old/linux/out/usr/gen_init_cpio" -t 0 files | gzip -n -9 > initramfs.cpio.gz
sha256sum android-init fixture.ext4 initramfs.cpio.gz fstab.tb371fc > SHA256SUMS
cat SHA256SUMS
