set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
out=/mnt/d/capture/test-258-ufs-bundle-autostart
base=/mnt/d/capture/test-257-ufs-collab-bundle/test-257.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio
test ! -e "$out/test-258.img"
printf '%s  %s\n' f6b379e65ca011b30b1d09953788f39f5259a61a94119695525a23442b6e76bc "$base" \
    6f8ed7062e77fc95c5485d1ea2e4a1ccf6f742977573f74fa27517fdd3b49b49 "$out/vendor-overlay.erofs" | sha256sum -c
cd "$(mktemp -d /var/tmp/tb371fc-258-autostart.XXXXXX)"
mkdir layer old-tree new-tree
mount -t erofs -o ro,loop "$out/vendor-overlay.erofs" layer
trap 'umount layer' EXIT
printf '%s  %s\n' 4b99809086cf2ad2f8368262fdc3326e5c4cea847973bd78809086c3c521471b layer/bin/tb371fc-autoconfig.sh | sha256sum -c
sh -n layer/bin/tb371fc-autoconfig.sh
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out old > before.header
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" old/ramdisk "$gen" ramdisk.gz \
    --replace "bin/vendor-overlay.erofs=$out/vendor-overlay.erofs"
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel old/kernel --dtb old/dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-258.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-258.img --out new > after.header
diff -u <(sed '/^ramdisk size:/d' before.header) <(sed '/^ramdisk size:/d' after.header)
cmp old/kernel new/kernel
cmp old/dtb new/dtb
for rev in old new; do
    gzip -dc "$rev/ramdisk" | (cd "$rev-tree"; cpio --quiet -idm --no-absolute-filenames)
    (cd "$rev-tree"; find . -printf '%P %y %m %U:%G %l\n' | LC_ALL=C sort) > "$rev.modes"
    (cd "$rev-tree"; find . \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) > "$rev.nodes"
done
cmp old.modes new.modes
cmp old.nodes new.nodes
diff -qr --no-dereference --exclude=vendor-overlay.erofs --exclude=dev old-tree new-tree
cmp "$out/vendor-overlay.erofs" new-tree/bin/vendor-overlay.erofs
test "$(stat -c %s test-258.img)" -lt 104857600
install -m0644 test-258.img after.header "$out/"
(cd "$out"; sha256sum test-258.img vendor-overlay.erofs > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)