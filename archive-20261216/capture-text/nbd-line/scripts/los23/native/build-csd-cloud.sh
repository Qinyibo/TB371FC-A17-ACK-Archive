#!/usr/bin/env bash
set -euo pipefail

project=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
linux_repo=${1:?supply a Git clone containing the Linux 6.18.64 baseline}
run=${2:?supply a new build directory outside any Git checkout}
variant=${3:-standard}
case "$variant" in
    standard|pseudo-nmi) ;;
    *) printf 'Unknown build variant: %s\n' "$variant" >&2; exit 2 ;;
esac
base=fd7cfd39c88596fec816639ad83cbf3e9d316372
baseline=$project/configs/los23/kernel-023.config
board_patch=$project/patches/archive/2026-11-28/tianma-effective.patch
watchdog_patch=$project/patches/archive/2026-11-29/qcom-wdt-arm-at-probe.patch
jobs=${TB371FC_BUILD_JOBS:-40}

git -C "$linux_repo" cat-file -e "$base^{commit}"
mkdir "$run"
run=$(realpath "$run")
source=$run/source
out=$run/out
mkdir "$source" "$out"
git -C "$linux_repo" archive "$base" | tar -xf - -C "$source"
git -C "$source" apply --check "$board_patch"
git -C "$source" apply "$board_patch"
patch --batch --fuzz=0 -d "$source" -p1 < "$watchdog_patch"

if [ "$variant" = pseudo-nmi ]; then
    git -C "$source" apply "$project/patches/archive/2026-11-29/arm64-backtrace-ipi-diagnostics.patch"
fi

export ARCH=arm64 LLVM=/usr/lib/llvm-21/bin/ LOCALVERSION=''
export PATH=/usr/lib/llvm-21/bin:$PATH
export KBUILD_BUILD_TIMESTAMP='2026-11-28 00:00:00 UTC'
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=build

cp "$baseline" "$out/.config"
"$source/scripts/config" --file "$out/.config" -e INTERCONNECT_QCOM_OSM_L3 -e CSD_LOCK_WAIT_DEBUG
if [ "$variant" = pseudo-nmi ]; then
    "$source/scripts/config" --file "$out/.config" -e ARM64_PSEUDO_NMI
fi
make -C "$source" O="$out" olddefconfig
if [ "$variant" = pseudo-nmi ]; then
    grep -Fx 'CONFIG_ARM64_PSEUDO_NMI=y' "$out/.config"
fi
"$source/scripts/diffconfig" "$baseline" "$out/.config" | tee "$run/config.diff"
for symbol in INTERCONNECT_QCOM_OSM_L3 CSD_LOCK_WAIT_DEBUG EVENT_TRACING RCU_STALL_COMMON WATCHDOG_HANDLE_BOOT_ENABLED; do
    grep -Fx "CONFIG_${symbol}=y" "$out/.config"
done

make -C "$source" O="$out" -j"$jobs" Image
cd "$out"
llvm-nm vmlinux > "$run/vmlinux.nm"
for symbol in __setup_csdlock_debug __csd_lock_wait __param_arm_at_probe \
    __tracepoint_ipi_raise __tracepoint_ipi_entry __tracepoint_csd_queue_cpu \
    __tracepoint_csd_function_entry __tracepoint_csd_function_exit; do
    grep -E "[[:space:]]${symbol}$" "$run/vmlinux.nm"
done
sha256sum .config arch/arm64/boot/Image | tee android-image.sha256
