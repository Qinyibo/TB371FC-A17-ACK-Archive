#!/bin/bash
set -euo pipefail
dir=/mnt/d/capture/test-234-vendor-native-misc
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
base=/mnt/d/capture/test-233-ramdisk-fstab-overlay/test-233.img
"$repo/tools/ack-workflow/pack-ufs-vendor-ram-overlay.sh" \
    /mnt/d/capture/test-230-ack-load-gauge/test-230.img /var/tmp/tb371fc-222-fbe-quota.kgMWlt \
    "$mk" "$dir/vendor-overlay.erofs" 5a16936433fff96780434e14096e1a967c2ab3f5c7d207458af71cc398b7a27f "$dir"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
printf '%s  %s\n' 636ec55371e7d036e8e129d1651e4169718ab5ae68535a4baaa3c0525046ee29 "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out old > old.header
python3 -B "$mk/unpack_bootimg.py" --boot_img "$dir/test-233.img" --out new > new.header
diff -u <(sed '/^ramdisk size:/d' old.header) <(sed '/^ramdisk size:/d' new.header)
cmp old/dtb new/dtb
cmp old/kernel new/kernel
for rev in old new; do
    mkdir "$rev/root"
    (cd "$rev/root"; gzip -dc ../ramdisk | cpio --quiet -idm --no-absolute-filenames)
done
diff -qr --no-dereference --exclude=vendor-overlay.erofs --exclude=dev old/root new/root
for rev in old new; do
    (cd "$rev/root"; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort) > "$rev.dev"
    (cd "$rev/root"; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) > "$rev.nodes"
done
cmp old.dev new.dev
cmp old.nodes new.nodes
cmp new/root/bin/vendor-overlay.erofs "$dir/vendor-overlay.erofs"
cd "$dir"
mv test-233.img test-234.img
sha256sum test-234.img > boot.sha256
sha256sum -c boot.sha256
cat boot.sha256
