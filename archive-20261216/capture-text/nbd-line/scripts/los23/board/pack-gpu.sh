#!/usr/bin/env bash
set -euo pipefail
base=/hy-tmp/tb371fc-migration
run=$base/runs/adreno-device01-73193d6
touch=$base/runs/tianma-touch-device01-73193d6
prior=$base/runs/recovery-package-20261128
sysroot=$base/tool-cache/noble-arm64-r108/sysroot
mkbootimg=$base/tool-cache/mkbootimg-167f905b0c2bf311fedb039e8b30840176750ae8/repo-github-mirror
runtime=$run/mesa-runtime/runtime.tar.gz
test -s "$runtime"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_V37_CARRIER="$prior/input/tb371fc-r108-kexec-v37-ufs-reset-initial-deassert.img"
export TB371FC_SOURCE_DISPLAY=tianma TB371FC_TOUCH_FIRMWARE="$touch/inputs/novatek_ts_tm_fw_6.bin"
export TB371FC_ADRENO_FIRMWARE="$run/firmware" TB371FC_ADRENO_RUNTIME="$runtime"
bash "$run/project/scripts/pack-tb371fc-source-recovery.sh" "$run/linux-adreno" - \
    "$prior/input/recovery-a-full-rollback.img" "$sysroot/usr/bin/busybox" "$mkbootimg" "$sysroot" "$run/recovery" \
    > "$run/pack.log" 2>&1 || { tail -55 "$run/pack.log" >&2; exit 1; }
cmp "$touch/recovery/payload/Image" "$run/recovery/payload/Image"
cmp "$touch/recovery/payload/cmdline" "$run/recovery/payload/cmdline"
mkdir "$run/transfer"
ln "$run/recovery/tb371fc-source-recovery.img" "$run/transfer/tb371fc-source-recovery.img"
cp "$run/recovery/SHA256SUMS" "$run/transfer/recovery.sha256"
cp "$run/recovery/payload/SHA256SUMS" "$run/transfer/stage2.sha256"
(cd "$run/mesa-runtime"; sha256sum runtime.tar.gz) > "$run/transfer/mesa-runtime.sha256"
cp "$run/firmware.sha256" "$run/arm-deps.sha256" "$run/pack.log" "$run/mesa-runtime/runtime-files.sha256" "$run/transfer/"
tar -C "$run/transfer" -cf - . | gzip -1
