#!/bin/bash
set -euo pipefail
root=$(mktemp -d)
cleanup() {
    if mountpoint -q "$root"; then umount "$root"; fi
    rmdir "$root"
}
trap cleanup EXIT
image=/mnt/d/capture/test-186-ufs-recovery-audit/system.img
printf '%s  %s\n' 688c8152d360d0895142d538e83107a4445abfefacc57ef1df8eff0ecddfa4c9 "$image" | sha256sum -c
mount -t erofs -o ro,loop "$image" "$root"
find "$root" -maxdepth 1 -mindepth 1 -printf '%f %y\n' | LC_ALL=C sort
for init in "$root/system/bin/init" /var/tmp/tb371fc-229.bHg65N/new/android-init; do
    test -f "$init"
    printf '\n%s\n' "$init"
    strings "$init" | grep -m 8 -E 'mount point is forbidden on user build|fs_mgr_mount_overlayfs_fstab_entry|overlayfs_remove_missing_lowerdir|lowerdir='
done
