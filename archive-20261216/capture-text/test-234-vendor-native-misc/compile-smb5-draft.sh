#!/bin/bash
set -euo pipefail
root=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
patch=/mnt/c/Users/<HOSTUSER>/Documents/Codex/deepseek-bridge/workspaces/tb371fc-smb5-c22205f-offline-20261204/backport.patch
out=/mnt/d/capture/test-234-vendor-native-misc
config=/mnt/d/capture/test-222-ack-fbe-quota/.config
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
printf '%s  %s\n' 16af9309fc870237784ad2b925fda458fa03caecfac2396d137e96fa5dd1dd5f "$patch" | sha256sum -c
work=$(mktemp -d /var/tmp/tb371fc-smb5-compile.XXXXXX)
printf '%s\n' "$work"
mkdir "$work"/{source,upper,work,out}
cleanup() {
    if mountpoint -q "$work/source"; then umount "$work/source"; fi
}
trap cleanup EXIT
mount -t overlay overlay -o "lowerdir=$root,upperdir=$work/upper,workdir=$work/work" "$work/source"
git -C "$work/source" apply --check --whitespace=error "$patch"
git -C "$work/source" apply --whitespace=error "$patch"
cp "$config" "$work/out/.config"
"$work/source/scripts/config" --file "$work/out/.config" --module CHARGER_QCOM_SMB2
args=(-C "$work/source" "O=$work/out" ARCH=arm64 LLVM=1)
make "${args[@]}" olddefconfig
grep -Fx 'CONFIG_CHARGER_QCOM_SMB2=m' "$work/out/.config"
make "${args[@]}" -j4 drivers/power/supply/power_supply_core.o drivers/power/supply/qcom_smbx.o
for obj in power_supply_core qcom_smbx; do
    file "$work/out/drivers/power/supply/$obj.o"
    sha256sum "$work/out/drivers/power/supply/$obj.o"
done
