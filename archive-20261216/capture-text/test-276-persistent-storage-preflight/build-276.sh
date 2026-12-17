#!/bin/bash
set -euo pipefail

out=/mnt/d/capture/test-276-persistent-storage-preflight
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
test "$#" -eq 1
guard=$(realpath -e -- "$1")
gen=/var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio
base=/mnt/d/capture/test-273-ack-android-ordinary-boot/test-273-normal-android.img
base_work=$(cat "$out/wsl-workspace.txt")
[[ "$base_work" == /var/tmp/tb371fc-persistent-data.* ]]
work=$(mktemp -d /var/tmp/tb371fc-build-persistent.XXXXXX)
mkdir "$work/donor" "$work/rebuilt"
cleanup() {
    for dir in "$work/rebuilt" "$work/donor"; do
        if mountpoint -q "$dir"; then umount "$dir"; fi
    done
}
trap cleanup EXIT

mount -t erofs -o ro,loop "$base_work/ramdisk/bin/vendor-overlay.erofs" "$work/donor"
for variant in initialize normal; do
    target="$out/$variant"
    mkdir "$target"
    stage="$work/$variant"
    mkdir "$stage" "$stage/vendor" "$stage/readback"
    cp -a "$work/donor/." "$stage/vendor/"
    python3 -B "$out/stage-storage.py" "$base_work/ramdisk" "$stage/vendor" "$stage/ramdisk" "$variant"
    sh -n "$stage/ramdisk/init"
    sh -n "$stage/vendor/bin/tb371fc-autoconfig.sh"
    for rel in etc/fstab.tb371fc bin/tb371fc-autoconfig.sh; do
        touch -r "$work/donor/$rel" "$stage/vendor/$rel"
    done
    mkfs.erofs --quiet --preserve-mtime --mount-point=/vendor "$stage/vendor-overlay.erofs" "$stage/vendor"
    mount -t erofs -o ro,loop "$stage/vendor-overlay.erofs" "$work/rebuilt"
    test "$work/rebuilt/etc/fstab.tb371fc" -ef "$work/rebuilt/etc/fstab.qcom"
    python3 -B "$out/verify-vendor.py" "$work/donor" "$stage/vendor" "$work/rebuilt"
    umount "$work/rebuilt"
    python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" "$base_work/parts/ramdisk" "$gen" "$stage/ramdisk.gz" \
        --replace "init=$stage/ramdisk/init" --replace "fstab.tb371fc=$stage/ramdisk/fstab.tb371fc" \
        --replace "bin/tb371fc-android-guard=$guard" --replace "bin/vendor-overlay.erofs=$stage/vendor-overlay.erofs"
    (cd "$stage/readback"; gzip -dc "$stage/ramdisk.gz" | cpio --quiet -idm --no-absolute-filenames)
    for file in init fstab.tb371fc; do cmp "$stage/ramdisk/$file" "$stage/readback/$file"; done
    cmp "$guard" "$stage/readback/bin/tb371fc-android-guard"
    cmp "$stage/vendor-overlay.erofs" "$stage/readback/bin/vendor-overlay.erofs"
    diff -qr --no-dereference --exclude=init --exclude=fstab.tb371fc --exclude=tb371fc-android-guard --exclude=vendor-overlay.erofs --exclude=dev \
        "$base_work/ramdisk" "$stage/readback"
    for root in "$base_work/ramdisk" "$stage/readback"; do
        (cd "$root"; find . -printf '%P %y %m %U %G %l\n' | LC_ALL=C sort) > "$root.tree"
        (cd "$root"; find . \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) > "$root.devices"
    done
    cmp "$base_work/ramdisk.tree" "$stage/readback.tree"
    cmp "$base_work/ramdisk.devices" "$stage/readback.devices"
    python3 -B "$out/pack-with-ramdisk.py" "$base" "$stage/ramdisk.gz" "$target/test-276-$variant.img" | tee "$target/SHA256SUMS"
    cp "$stage/vendor/etc/fstab.tb371fc" "$target/vendor.fstab"
    cp "$stage/ramdisk/fstab.tb371fc" "$target/first-stage.fstab"
    (cd "$target"; sha256sum -c SHA256SUMS)
done
