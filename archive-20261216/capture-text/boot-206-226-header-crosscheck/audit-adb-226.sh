#!/bin/bash
set -euo pipefail
root=/mnt/d/capture/test-186-ufs-recovery-audit
opt=/mnt/d/capture/test-219-ack-fbe-scratch-data
w=$(mktemp -d /var/tmp/tb371fc-226-usb-audit.XXXXXX)
mkdir "$w/system" "$w/vendor"
cleanup() {
    for tree in vendor system; do
        if mountpoint -q "$w/$tree"; then umount "$w/$tree"; fi
        rmdir "$w/$tree"
    done
    rmdir "$w"
}
trap cleanup EXIT
mount -o ro,loop -t erofs "$root/system.img" "$w/system"
mount -o ro,loop -t erofs "$opt/vendor-219.img" "$w/vendor"
for tree in "$w/system" "$w/system/system" "$w/vendor"; do
    if [[ -d "$tree/etc/init" ]]; then
        echo "$tree"
        grep -Rl -E 'tb371fc_usb_adb|1d6b|ffs.adb|sys.usb.controller' "$tree/etc/init" --include='*.rc' | sort
    fi
done
for tree in "$w/system" "$w/system/system" "$w/vendor"; do
    if [[ -d "$tree/etc/init" ]]; then
        for file in "$tree"/etc/init/*tb371fc*adb*.rc "$tree"/etc/init/*tb371fc*usb*.rc; do
            if [[ -f "$file" ]]; then
                printf '\n--- %s ---\n' "$file"
                cat "$file"
            fi
        done
    fi
done
for prop in "$w/system"/{,system/}build.prop "$w/vendor"/build.prop; do
    if [[ -f "$prop" ]]; then
        grep -H -E '^(ro\.adb\.secure|ro\.debuggable|persist\.sys\.usb\.config|vendor\.usb\.controller)=' "$prop" || true
    fi
done
