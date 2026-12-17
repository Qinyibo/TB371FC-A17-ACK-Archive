#!/usr/bin/env bash
set -euo pipefail
capture=/mnt/d/capture/test-245-ack-dual-panel-modes
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
out=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
base=/mnt/d/capture/test-236-gzip-loader-control/test-236.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
work=$(mktemp -d /var/tmp/tb371fc-245-panel.XXXXXX)
printf 'ext4 build: %s\n' "$work"
src="$out/source"
panel=panel-novatek-nt36523
rel=drivers/gpu/drm/panel
module="bin/$panel.ko"
printf '%s  %s\n' 320f5e46b0f304b4b4b71d3587bbdfdb66dec9243d5bde91e240c4c832379cbf "$base" | sha256sum -c
mkdir -p "$work/$rel"
cp "$src/$rel/$panel.c" "$work/$rel/"
cd "$work"
patch --dry-run --fuzz=0 -p1 < "$capture/panel.patch"
patch --fuzz=0 -p1 < "$capture/panel.patch"
if grep -q '#include "' "$rel/$panel.c"; then
    sed -n '/#include "/s/.*"\(.*\)".*/\1/p' "$rel/$panel.c" | while read -r header; do
        cp "$src/$rel/$header" "$rel/"
    done
fi
printf 'obj-m := %s.o\n' "$panel" > "$rel/Makefile"
make -C "$src" O="$out" M="$work/$rel" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j4 modules
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out old > before.header
mkdir old/tree
gzip -dc old/ramdisk | (cd old/tree; cpio --quiet -idm --no-absolute-filenames)
oldmod="old/tree/$module"
newmod="$rel/$panel.ko"
test "$(modinfo -F vermagic "$oldmod")" = "$(modinfo -F vermagic "$newmod")"
test "$(modinfo -F name "$oldmod")" = "$(modinfo -F name "$newmod")"
diff -u <(modprobe --dump-modversions "$oldmod" | sort) <(modprobe --dump-modversions "$newmod" | sort)
modinfo -F vermagic "$newmod"
sha256sum "$oldmod" "$newmod"
gen="$out/usr/gen_init_cpio"
test -x "$gen"
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" old/ramdisk "$gen" ramdisk.gz --replace "$module=$newmod"
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel old/kernel --dtb old/dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-245.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-245.img --out new > after.header
diff -u <(sed '/^ramdisk size:/d' before.header) <(sed '/^ramdisk size:/d' after.header)
cmp old/kernel new/kernel
cmp old/dtb new/dtb
mkdir new/tree
gzip -dc new/ramdisk | (cd new/tree; cpio --quiet -idm --no-absolute-filenames)
diff -qr --no-dereference --exclude="$panel.ko" --exclude=dev old/tree new/tree
for lane in old new; do
    (cd "$lane/tree"; find . -printf '%P %y %m %U:%G %l\n' | LC_ALL=C sort) > "$lane.tree"
    (cd "$lane/tree"; find . \( -type c -o -type b \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) > "$lane.nodes"
done
cmp old.tree new.tree
cmp old.nodes new.nodes
cmp "$newmod" "new/tree/$module"
test "$(stat -c %s test-245.img)" -le 104857600
install -m0644 test-245.img after.header "$newmod" "$capture/"
(cd "$capture"; sha256sum test-245.img "$panel.ko" > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
