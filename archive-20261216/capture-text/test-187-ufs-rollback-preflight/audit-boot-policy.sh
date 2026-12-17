#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-186-ufs-recovery-audit
root=$(mktemp -d /var/tmp/tb371fc-native-policy.XXXXXX)
mkdir -p "$root"/{system,vendor}
cleanup() {
    for p in vendor system; do
        if mountpoint -q "$root/$p"; then umount "$root/$p"; fi
    done
    rmdir "$root"/{vendor,system} "$root"
}
trap cleanup EXIT
mount -o ro,loop -t erofs "$dst/system.img" "$root/system"
mount -o ro,loop -t erofs "$dst/vendor.img" "$root/vendor"
cd "$root/system"
echo '-- Legacy boot references in native init and fstab --'
rg_cmd() { grep -rHnE "$@" || test "$?" -eq 1; }
rg_cmd --include='*.rc' --include='fstab.*' '/dev/(block/)?loop[0-9]|/system\.raw|/vendor\.raw|/data\.raw|tb371fc_usb_adb' \
    system/etc/init system/etc "$root/vendor/etc/init" "$root/vendor/etc" | sort -u | head -90
echo '-- GSI native /system_ext and /product mount policy --'
ls -ld product system_ext odm
if test -f system/system_ext/etc/init/config/skip_mount.cfg; then
    cat system/system_ext/etc/init/config/skip_mount.cfg
else
    echo 'Missing skip_mount.cfg'
fi
echo '-- SELinux mapping version --'
cat "$root/vendor/etc/selinux/plat_sepolicy_vers.txt"
echo '-- SELinux policy inputs --'
for sub in system/etc/selinux system/system_ext/etc/selinux system/product/etc/selinux "$root/vendor/etc/selinux"; do
    find "$sub" -maxdepth 2 -type f \
        \( -name '*.cil' -o -name '*.sha256' -o -name '*version*' -o -name 'precompiled_sepolicy' \) \
        -printf '%p %s\n' 2>/dev/null || true
done
echo '-- Precompiled policy hash markers --'
for component in plat product system_ext; do
    case "$component" in
        plat) sub=system/etc/selinux;;
        product) sub=system/product/etc/selinux;;
        system_ext) sub=system/system_ext/etc/selinux;;
    esac
    base=$component"_sepolicy_and_mapping.sha256"
    if test -f "$sub/$base"; then
        printf '%s ' "$component"
        if cmp -s "$sub/$base" "$root/vendor/etc/selinux/precompiled_sepolicy.$base"; then
            echo matches
        else
            echo differs
        fi
    else
        echo "$component reference absent"
    fi
done
sha256sum "$root/vendor/etc/selinux/precompiled_sepolicy"
echo '-- Local policy tools --'
for cmd in secilc checkpolicy sesearch getenforce; do command -v "$cmd" || true; done
cd /
