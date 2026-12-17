#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-184-ack-ufs-fbe
src=/mnt/d/capture/test-182-ack-ufs-payloads/images
ref=/var/tmp/tb371fc-ack-ufs-readonly.pLDfZn
tmp=$(mktemp -d /var/tmp/tb371fc-native-init.XXXXXX)
mkdir "$tmp/system" "$tmp/vendor"
cleanup() {
    cd /
    if mountpoint -q "$tmp/vendor"; then umount "$tmp/vendor"; fi
    if mountpoint -q "$tmp/system"; then umount "$tmp/system"; fi
    rmdir "$tmp/vendor" "$tmp/system" "$tmp"
}
trap cleanup EXIT
mount -o ro,loop -t erofs "$src/system.img" "$tmp/system"
mount -o ro,loop -t erofs "$src/vendor.img" "$tmp/vendor"
printf 'Boot candidates on system:\n'
(
    cd "$tmp/system"
    ls -ld init system/bin/init first_stage_ramdisk 2>/dev/null || true
    for file in init system/bin/init; do
        if [ -f "$file" ] && [ ! -L "$file" ]; then
            file "$file"
            sha256sum "$file"
            readelf -l "$file" | grep -E 'INTERP|interpreter' || true
        fi
    done
    grep -E '^ro\.(build|system\.build)\.version\.(sdk|release|incremental|security_patch)=' system/build.prop || true
)
printf '\nPre-Android recovery launcher:\n'
grep -En 'switch_root|chroot|selinux_setup|second_stage|/android_init|dsi_delay|watchdog|loop' "$ref/stage2/init" || true
printf '\nVendor storage fstab and early props:\n'
(
    cd "$tmp/vendor"
    file etc/fstab.qcom
    find etc/init/hw -maxdepth 1 -iname 'init*' -printf '%f %l\n' | sort
    sed -n '36,62p' etc/fstab.qcom
    sed -n '73,114p' etc/init/hw/init.target.rc
    grep -rEn --include='*.rc' -- 'mount_all|mount_fstab|fbe|vold' etc/init | head -40 || true
    grep -Hn -E 'wrappedkey|/metadata|[[:space:]]/data[[:space:]]|[[:space:]]/misc[[:space:]]' etc/fstab* 2>/dev/null || true
    for entry in lib/modules/modules.load lib/modules/modules.alias; do
        if [ -e "$entry" ]; then printf '%s present\n' "$entry"; fi
    done
)
