#!/usr/bin/env bash
set -euo pipefail

project=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
previous=$(realpath "${1:?supply the previous kmsg SysRq recovery build directory}")
tianma=$(realpath "${2:?supply the prior Tianma hardware run}")
kernel=$(realpath "${3:?supply the pseudo-NMI kernel output directory}")
output=${4:?supply a new output directory}
contrast=${5:-}
case "$contrast" in
    ""|thp-off|single-cpu) ;;
    *) printf 'Unknown contrast: %s\n' "$contrast" >&2; exit 2 ;;
esac
cloud=$(realpath "$tianma/../..")
mkbootimg=$cloud/tool-cache/mkbootimg-167f905b0c2bf311fedb039e8b30840176750ae8/repo-github-mirror
sysroot=$cloud/tool-cache/noble-arm64-r108/sysroot
cpio=$tianma/linux/out/usr/gen_init_cpio

(cd "$previous/payload"; sha256sum -c SHA256SUMS)
(cd "$kernel"; sha256sum -c android-image.sha256)
grep -Fx 'CONFIG_ARM64_PSEUDO_NMI=y' "$kernel/.config"
if grep -Eq '(^| )(irqchip.gicv3_pseudo_nmi|transparent_hugepage|maxcpus)=' "$previous/payload/cmdline"; then
    printf 'Baseline already sets a diagnostic command-line parameter\n' >&2
    exit 2
fi

mkdir "$output"
cd "$output"
mkdir payload transfer
cp "$kernel/arch/arm64/boot/Image" payload/
cp "$previous/payload/"{board.dtb,initramfs.cpio.gz,memory-audit.json} payload/
cmdline="$(cat "$previous/payload/cmdline") irqchip.gicv3_pseudo_nmi=1"
case "$contrast" in
    thp-off) cmdline+=' transparent_hugepage=never' ;;
    single-cpu) cmdline+=' maxcpus=1' ;;
esac
printf '%s\n' "$cmdline" > payload/cmdline
(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)

export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
image=$PWD/transfer/tb371fc-android16-firststage.img
bash "$tianma/project/scripts/build-tb371fc-r108-recovery-load-check.sh" \
    --source-handoff --reboot-helper "$tianma/linux/tb371fc-reboot" \
    "$tianma/recovery/pinned-v37/kernel" \
    "$cloud/runs/recovery-package-20261128/input/recovery-a-full-rollback.img" \
    "$sysroot/usr/bin/busybox" "$cpio" "$mkbootimg" "$sysroot" "$PWD/payload" "$image"
python3 "$project/scripts/extract-tb371fc-qemu-inputs.py" "$image" readback
for name in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp "payload/$name" "readback/$name"
done
(cd transfer; sha256sum tb371fc-android16-firststage.img > recovery.sha256)
cp payload/SHA256SUMS transfer/stage2.sha256
cp "$kernel/.config" transfer/kernel.config
cp "$kernel/android-image.sha256" transfer/kernel.sha256
cp "$previous/transfer/"{images.sha256,transport.sha256} transfer/
