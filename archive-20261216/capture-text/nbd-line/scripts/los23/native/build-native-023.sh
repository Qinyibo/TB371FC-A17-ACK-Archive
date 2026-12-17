#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
test -s transport.sha256
test -s ../Image-023
base=/hy-tmp/tb371fc-migration
old=$base/runs/tianma-device01-73193d6
first=$base/runs/android16-firststage-device01-73193d6
gpu=$base/runs/adreno-device01-73193d6
prior=$base/runs/recovery-package-20261128
sysroot=$base/tool-cache/noble-arm64-r108/sysroot
mkbootimg=$base/tool-cache/mkbootimg-167f905b0c2bf311fedb039e8b30840176750ae8/repo-github-mirror
mkdir -p payload transfer-023
compiler=(aarch64-linux-gnu-gcc-12 -static -s -O2 -Wall -Wextra -Werror)
"${compiler[@]}" sparse.c -o receive-sparse
python3 - "$first" <<'PY'
from pathlib import Path
import re
import sys
base = Path(sys.argv[1])
guard = (base / 'tools-test-005/firststage-guard.c').read_text()
guard = re.sub(r'static int attach_fixture\(void\).*?(?=static void send_line)', '', guard, flags=re.S)
guard = guard.replace('lock_ufs() || attach_fixture()', 'lock_ufs()')
guard = guard.replace('seconds() + 95', 'seconds() + 1150')
guard = guard.replace('strstr(message, "TB371FC_ANDROID_FIRSTSTAGE_PASS") ||', 'strstr(message, "TB371FC_NATIVE_SYS_BOOT_COMPLETED") ||')
guard = guard.replace('strstr(message, "init:")', 'strstr(message, "TB371FC-LINUX618-DIAG:") || strstr(message, "init:")')
guard = guard.replace('strstr(message, "TB371FC_ANDROID_"))', 'strstr(message, "TB371FC_ANDROID_") ||\n            strstr(message, "TB371FC_NATIVE_"))')
guard = guard.replace('strstr(message, "init:")', 'strstr(message, "TB371FC-LINUX618-DIAG:") || strstr(message, "init:")')
Path('guard.c').write_text(guard)
init = (base / 'stage2-test-005/init').read_text()
start = init.index("if ! \"$bb\" grep -qw 'tb371fc.pon-bootloader=1'")
end = init.index('remaining=30\n', start)
wait = init.index('while :; do\n    if read -r state', end)
Path('init').write_text(init[:start] + init[end:wait] + Path('start-native.sh').read_text())
sizes = {name.removesuffix('.gz'): int(size) for size, name in map(str.split, Path('transport.sizes').read_text().splitlines()) if name != 'total'}
rows = [(name.removesuffix('.raw'), digest) for digest, name in map(str.split, Path('images.sha256').read_text().splitlines())]
Path('image-list').write_text(''.join(f'{name} {sizes[name]} {digest}\n' for name, digest in rows))
PY
"${compiler[@]}" guard.c -o guard
bash -n init
firstram=$first/stage2-test-005
cat > files <<LIST
dir /bin 0755 0 0
dir /dev 0755 0 0
dir /proc 0755 0 0
dir /sys 0755 0 0
dir /system 0755 0 0
dir /vendor 0755 0 0
dir /mnt 0755 0 0
dir /metadata 0755 0 0
dir /tb371fc-images 0700 0 0
dir /debug_ramdisk 0755 0 0
dir /second_stage_resources 0755 0 0
nod /dev/console 0600 0 0 c 5 1
nod /dev/kmsg 0600 0 0 c 1 11
nod /dev/null 0666 0 0 c 1 3
nod /dev/loop0 0600 0 0 b 7 0
nod /dev/loop1 0600 0 0 b 7 1
nod /dev/loop2 0600 0 0 b 7 2
file /init init 0755 0 0
file /android-init $firstram/android-init 0755 0 0
file /bin/busybox $firstram/busybox 0755 0 0
file /bin/tb371fc-reboot $firstram/reboot-helper 0755 0 0
file /bin/tb371fc-autoreturn $firstram/autoreturn 0644 0 0
file /bin/tb371fc-modules $firstram/modules 0644 0 0
file /bin/tb371fc-android-guard guard 0755 0 0
file /bin/tb371fc-sparse receive-sparse 0755 0 0
file /tb371fc-image-list image-list 0444 0 0
file /fstab.tb371fc fstab.first 0444 0 0
LIST
if [ -e "$gpu/firmware/a650_sqe.fw" ]; then
    printf '%s\n' 'dir /lib 0755 0 0' 'dir /lib/firmware 0755 0 0' 'dir /lib/firmware/qcom 0755 0 0' >> files
    for f in "$gpu/firmware/"*; do
        if [ -f "$f" ]; then
            printf 'file /lib/firmware/qcom/%s %s 0644 0 0\n' "${f##*/}" "$f" >> files
        fi
    done
fi
"$old/linux/out/usr/gen_init_cpio" -t 0 files | gzip -n -9 > payload/initramfs.cpio.gz
cp ../Image-023 payload/Image
cp "$gpu/recovery/payload/"{board.dtb,memory-audit.json} payload/
sed 's/ enforcing=0/ console=ttyGS0 androidboot.verifiedbootstate=orange/' "$first/payload-test-005/cmdline" > payload/cmdline
(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
image=$PWD/transfer-023/tb371fc-android16-firststage.img
bash "$old/project/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff --reboot-helper "$old/linux/tb371fc-reboot" \
    "$old/recovery/pinned-v37/kernel" "$prior/input/recovery-a-full-rollback.img" \
    "$sysroot/usr/bin/busybox" "$old/linux/out/usr/gen_init_cpio" "$mkbootimg" "$sysroot" "$PWD/payload" "$image"
rm -rf readback
python3 "$old/project/scripts/extract-tb371fc-qemu-inputs.py" "$image" readback
for name in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp "payload/$name" "readback/$name"
done
(cd transfer-023; sha256sum tb371fc-android16-firststage.img > recovery.sha256)
cp payload/SHA256SUMS transfer-023/stage2.sha256
cp ../kernel-023.config images.sha256 transport.sha256 image-list transfer-023/
