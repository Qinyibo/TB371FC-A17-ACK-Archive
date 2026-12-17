#!/usr/bin/env bash
set -euo pipefail

capture=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
ramdisk=/var/tmp/tb371fc-a17-qs-boot.66pltp/root
temp=$(mktemp -d /var/tmp/tb371fc-vendor-audit.XXXXXX)
mkdir "$temp/vendor" "$temp/postinstall"
cleanup() {
    if mountpoint -q "$temp/postinstall"; then umount "$temp/postinstall"; fi
    if mountpoint -q "$temp/vendor"; then umount "$temp/vendor"; fi
}
trap cleanup EXIT
mount -t erofs -o loop,ro "$capture/vendor_a_RC19h-aidlwifi.img" "$temp/vendor"
mount -t erofs -o loop,ro "$ramdisk/bin/vendor-overlay.erofs" "$temp/postinstall"

for name in etc/fstab.tb371fc etc/init/hw/init.target.rc etc/init/init.tb371fc.adsp.rc \
    etc/init/init.tb371fc.video.rc etc/ueventd.rc etc/init/android.hardware.bluetooth-service.btlinux.rc; do
    printf '\n%s\n' "$name"
    if diff -U 2 --label "physical/$name" --label "effective/$name" \
        "$temp/vendor/$name" "$temp/postinstall/$name"; then
        printf 'Identical\n'
    else
        status=$?
        test "$status" -eq 1
    fi
done

find "$temp/vendor/etc/init" "$temp/vendor/etc/vintf" -type f -exec \
    grep -HnE '^[[:space:]]*service .*btlinux|^service .*oem_2901|tb371fc-autoconfig|vendor\.qti.*(composer|codec2)' {} +
