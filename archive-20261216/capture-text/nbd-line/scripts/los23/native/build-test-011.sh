#!/usr/bin/env bash
set -euo pipefail
previous=$(realpath "${1:?supply native-test-010-apex-label}")
tianma=$(realpath "${2:?supply the prior Tianma hardware run}")
cloud=$(realpath "$tianma/../..")
mkbootimg=$cloud/tool-cache/mkbootimg-167f905b0c2bf311fedb039e8b30840176750ae8/repo-github-mirror
sysroot=$cloud/tool-cache/noble-arm64-r108/sysroot
candidate=native-test-011
case ${3:-} in
    '') ;;
    --retain-watchdog) candidate=native-test-012 ;;
    *) printf 'Unknown option: %s\n' "$3" >&2; exit 2 ;;
esac
output="$(dirname "$previous")/$candidate"
mkdir "$output"
cd "$output"
mkdir payload transfer-023
cp "$previous/payload/"{Image,board.dtb,initramfs.cpio.gz,memory-audit.json} payload/
if [ "$candidate" = native-test-012 ]; then
    python3 - "$previous" "$PWD" <<'PY'
from pathlib import Path
import sys

previous, target = map(Path, sys.argv[1:])
source = (previous / 'init').read_text()
start = source.index('# NOWAYOUT keeps the timer armed across close')
end = source.index('exec /bin/tb371fc-android-guard handoff', start)
marker = "printf '<6>TB371FC_NATIVE_WATCHDOG_RETAINED\\n' > /dev/kmsg\n"
(target / 'init').write_text(source[:start] + marker + source[end:])
entries = []
for line in (previous / 'files').read_text().splitlines():
    fields = line.split()
    if fields[0] == 'file' and not Path(fields[2]).is_absolute():
        root = target if fields[1] == '/init' else previous
        fields[2] = str(root / fields[2])
        line = ' '.join(fields)
    entries.append(line)
(target / 'files').write_text('\n'.join(entries) + '\n')
PY
    bash -n init
    "$tianma/linux/out/usr/gen_init_cpio" -t 0 files | gzip -n -9 > payload/initramfs.cpio.gz
fi
printf '%s printk.devkmsg=on loglevel=8\n' "$(cat "$previous/payload/cmdline")" > payload/cmdline
(cd payload && sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
image=$PWD/transfer-023/tb371fc-android16-firststage.img
bash "$tianma/project/scripts/build-tb371fc-r108-recovery-load-check.sh" \
    --source-handoff --reboot-helper "$tianma/linux/tb371fc-reboot" \
    "$tianma/recovery/pinned-v37/kernel" \
    "$cloud/runs/recovery-package-20261128/input/recovery-a-full-rollback.img" \
    "$sysroot/usr/bin/busybox" "$tianma/linux/out/usr/gen_init_cpio" \
    "$mkbootimg" "$sysroot" "$PWD/payload" "$image"
python3 "$tianma/project/scripts/extract-tb371fc-qemu-inputs.py" "$image" readback
for name in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp "payload/$name" "readback/$name"
done
(cd transfer-023 && sha256sum tb371fc-android16-firststage.img > recovery.sha256)
cp payload/SHA256SUMS transfer-023/stage2.sha256
cp "$previous/transfer-023/"{kernel-023.config,images.sha256,transport.sha256,image-list} transfer-023/
