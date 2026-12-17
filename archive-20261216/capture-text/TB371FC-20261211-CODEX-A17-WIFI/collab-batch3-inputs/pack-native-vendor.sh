#!/usr/bin/env bash
set -euo pipefail

vendor=${1:?Pass the prepared vendor tree}
image=${2:?Pass a new EROFS image path}
capture=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
test ! -e "$image"
case "$(realpath -- "$vendor")" in
    /var/tmp/tb371fc-native-vendor.*/vendor) ;;
    *) echo 'Expected an isolated native vendor stage' >&2; exit 1 ;;
esac
for forbidden in bin/tb371fc-autoconfig.sh etc/init/tb371fc-autoconfig.rc \
    bin/hw/android.hardware.bluetooth-service.btlinux etc/init/android.hardware.bluetooth-service.btlinux.rc \
    lib/hw/vulkan.adreno.so lib64/hw/vulkan.adreno.so; do
    test ! -e "$vendor/$forbidden" && test ! -L "$vendor/$forbidden"
done
python3 -B "$capture/audit-labels.py" "$vendor"
work=$(mktemp -d /var/tmp/tb371fc-native-vendor-check.XXXXXX)
mkdir "$work/vendor"
cleanup() {
    if mountpoint -q "$work/vendor"; then umount "$work/vendor"; fi
}
trap cleanup EXIT

mkfs.erofs -zlz4hc -T 1230768000 --mount-point=/vendor "$work/vendor.img" "$vendor"
test "$(stat -c %s "$work/vendor.img")" -le 580661248
fsck.erofs "$work/vendor.img"
mount -t erofs -o loop,ro "$work/vendor.img" "$work/vendor"
python3 -B "$capture/audit-labels.py" "$work/vendor"
cmp "$work/vendor/apex/com.android.hardware.audio.apex" "$vendor/apex/com.android.hardware.audio.apex"
cmp "$work/vendor/etc/fstab.tb371fc" "$vendor/etc/fstab.tb371fc"
cmp "$work/vendor/etc/wifi/vendor_hals/emu.xml" "$vendor/etc/wifi/vendor_hals/emu.xml"
install -m 0644 "$work/vendor.img" "$image"
stat -c '%s %n' "$image"
sha256sum "$image"
