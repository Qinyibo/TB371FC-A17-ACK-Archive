#!/bin/bash
set -euo pipefail
src=/mnt/d/capture/test-186-ufs-recovery-audit
work=$(mktemp -d /var/tmp/tb371fc-ufs-vold-start.XXXXXX)
mkdir "$work"/{system,vendor}
cleanup() {
    cd /
    if mountpoint -q "$work/vendor"; then umount "$work/vendor"; fi
    if mountpoint -q "$work/system"; then umount "$work/system"; fi
    rmdir "$work"/{system,vendor} "$work"
}
trap cleanup EXIT
mount -o ro,loop -t erofs "$src/system.img" "$work/system"
mount -o ro,loop -t erofs "$src/vendor.img" "$work/vendor"
cd "$work"
grep -rInE --include='*.rc' '^[[:space:]]*(start vold|service vold|exec_start wait_for_keymaster|service wait_for_keymaster|on (early-fs|late-fs)|start .*keymint|class_start early_hal|start keystore2)' \
    system/system/etc/init vendor/etc/init
printf '\nMaintenance services and readiness executable:\n'
ls -l system/system/bin/{vdc,vold,wait_for_keymaster,make_f2fs} vendor/bin/hw/*keymint* 2>/dev/null || :
grep -rInE --include='*.rc' 'interface .*IKeyMintDevice|interface .*IGatekeeper|^service .*keymint|^service .*gatekeeper' \
    system/system/etc/init vendor/etc/init || :
