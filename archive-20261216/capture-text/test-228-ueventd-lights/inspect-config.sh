#!/bin/bash
set -euo pipefail
source=/mnt/d/capture/test-219-ack-fbe-scratch-data/vendor-219.img
system=/mnt/d/capture/test-186-ufs-recovery-audit/system.img
w=$(mktemp -d /var/tmp/tb371fc-ueventd-inspect.XXXXXX)
mkdir "$w/vendor" "$w/system"
cleanup(){
    for part in system vendor; do
        if mountpoint -q "$w/$part"; then umount "$w/$part"; fi
        rmdir "$w/$part"
    done
    rmdir "$w"
}
trap cleanup EXIT
printf '%s  %s\n' 8afa95f5afaa3590a79ba98cc16c0b0b863a926198c4906ab33e7f7079274d18 "$source" | sha256sum -c
mount -t erofs -o ro,loop "$source" "$w/vendor"
mount -t erofs -o ro,loop "$system" "$w/system"
for path in "$w/vendor/"{,etc/}ueventd.rc "$w/system/"{,system/}etc/ueventd.rc; do
    if [[ -e "$path" ]]; then
        printf '\n%s\n' "$path"
        stat -c '%a:%u:%g %s' "$path"
        grep -n -Ei '(^import|backlight|brightness)' "$path" || true
    fi
done
