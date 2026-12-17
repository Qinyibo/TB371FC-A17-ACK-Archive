#!/usr/bin/env bash
set -euo pipefail
base=/hy-tmp/tb371fc-migration
old=$base/runs/tianma-device01-73193d6
run=$base/runs/android16-firststage-device01-73193d6
source=$old/linux/source
out=$run/out
config=$old/project/configs/tb371fc-linux618-android16-mainline.config
export PATH=/usr/lib/llvm-21/bin:$PATH ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=linux618 KBUILD_BUILD_VERSION=1 KCONFIG_NOTIMESTAMP=1
KBUILD_BUILD_TIMESTAMP=$(git -C "$source" show -s --format=%cD HEAD)
export KBUILD_BUILD_TIMESTAMP
export CCACHE_DIR=$base/ccache
mkdir -p "$out"
cp "$old/linux/out/.config" "$out/.config"
cat > "$run/android-firststage.config" <<'FRAGMENT'
CONFIG_LOCALVERSION="-tb371fc-android16-firststage"
CONFIG_USB_CONFIGFS_F_FS=y
CONFIG_DEVTMPFS=y
CONFIG_DEVTMPFS_MOUNT=y
CONFIG_SECURITYFS=y
CONFIG_RD_LZ4=y
FRAGMENT
(cd "$out"; "$source/scripts/kconfig/merge_config.sh" -m -O "$out" "$out/.config" "$config" "$run/android-firststage.config") > "$run/merge-config.log"
make -C "$source" O="$out" CC='ccache clang' olddefconfig >> "$run/merge-config.log" 2>&1
for symbol in ANDROID_BINDER_IPC ANDROID_BINDERFS SECURITY_SELINUX AUDIT BLK_DEV_DM DM_VERITY EXT4_FS EROFS_FS F2FS_FS PSI USERFAULTFD USB_CONFIGFS_F_FS USB_CONFIGFS_ACM QCOM_WDT WATCHDOG_SYSFS SCSI_UFS_QCOM DEVTMPFS RD_LZ4; do
    grep -Fx "CONFIG_$symbol=y" "$out/.config"
done
make -C "$source" O="$out" CC='ccache clang' -j 14 Image > "$run/build.log" 2>&1 || { tail -45 "$run/build.log"; exit 1; }
sha256sum "$out/.config" "$out/arch/arm64/boot/Image" "$config" "$run/android-firststage.config" > "$run/build.sha256"
cat "$out/include/config/kernel.release" "$run/build.sha256"
