#!/bin/bash
set -euo pipefail
build=/var/tmp/tb371fc-238.Ahrf7L
w=$(mktemp -d "$build/package.XXXXXX")
d=/mnt/d/capture/test-238-xbl-log-control
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
cd "$w"
ln -s "$build/base" "$build/base.header" "$build/mod" .
mkdir tree
(cd tree; gzip -dc ../base/ramdisk | cpio --quiet -idm --no-absolute-filenames)
cp base/dtb diagnostic.dtb
node='/reserved-memory/res_xbl_uefi_log_region@80880000'
test "$(fdtget -t x diagnostic.dtb /reserved-memory '#address-cells')" = 2
test "$(fdtget -t x diagnostic.dtb /reserved-memory '#size-cells')" = 2
fdtput -c diagnostic.dtb "$node"
fdtput -t x diagnostic.dtb "$node" reg 0 80880000 0 14000
fdtput -t s diagnostic.dtb "$node" compatible lenovo,tb371fc-xbl-uefi-log
fdtput diagnostic.dtb "$node" no-map
test "$(fdtget -t x diagnostic.dtb "$node" reg)" = '0 80880000 0 14000'
fdtget -p diagnostic.dtb "$node" | grep -qx no-map
cp diagnostic.dtb undo.dtb
fdtput -r undo.dtb "$node"
diff -u <(dtc -q -q -I dtb -O dts -s base/dtb) <(dtc -q -q -I dtb -O dts -s undo.dtb)
sed 's/\r$//' "$d/read-xbl-log.sh" > tree/bin/read-xbl-log.sh
chmod 0755 tree/bin/read-xbl-log.sh
install -m0644 mod/tb371fc-xbl-log.ko tree/bin/
python3 - <<'PY'
from pathlib import Path
init = Path("tree/init")
old = init.read_bytes()
anchor = b"printf 'TB371FC_PSTORE_END\\n' > /dev/ttyGS0\n"
assert old.count(anchor) == 1
init.write_bytes(old.replace(anchor, anchor +
    b"if ! /bin/busybox sh /bin/read-xbl-log.sh > /dev/ttyGS0 2>&1; then\n"
    b"    log 'TB371FC_XBL_CONTROL_FAILED'\n"
    b"fi\n"))
PY
/bin/dash -n tree/bin/read-xbl-log.sh tree/init
tools=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification/tools/ack-workflow
out=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
python3 -B "$tools/repack-initramfs.py" base/ramdisk "$out/usr/gen_init_cpio" diagnostic.ramdisk \
    --replace init="$w/tree/init" \
    --replace bin/tb371fc-xbl-log.ko="$w/mod/tb371fc-xbl-log.ko" \
    --add-executable bin/read-xbl-log.sh="$w/tree/bin/read-xbl-log.sh"
mkdir verify-tree
(cd verify-tree; gzip -dc ../diagnostic.ramdisk | cpio --quiet -idm --no-absolute-filenames)
diff -qr --no-dereference -x dev tree verify-tree
for dir in tree verify-tree; do
    (cd "$dir"; find . -printf '%P %y %m %U:%G\n' | LC_ALL=C sort) > "$dir.nodes"
(cd "$dir"; find . '(' -type b -o -type c ')' -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) > "$dir.rdev"
done
cmp tree.nodes verify-tree.nodes
cmp tree.rdev verify-tree.rdev
cmdline=$(sed -n 's/^command line args: //p' base.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb diagnostic.dtb --ramdisk diagnostic.ramdisk --cmdline "$cmdline" --output test-238.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-238.img --out after > after.header
cmp base/kernel after/kernel
cmp diagnostic.dtb after/dtb
cmp diagnostic.ramdisk after/ramdisk
diff -u <(sed -E '/^(ramdisk size|dtb size):/d' base.header) <(sed -E '/^(ramdisk size|dtb size):/d' after.header)
test "$(stat -c %s test-238.img)" -le 104857600
install -m0644 test-238.img "$d/"
cd "$d"
sha256sum test-238.img > SHA256SUMS
sha256sum -c SHA256SUMS
stat -c 'bytes=%s' test-238.img
cat SHA256SUMS

