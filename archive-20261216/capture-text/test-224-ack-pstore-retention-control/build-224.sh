#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
dst=/mnt/d/capture/test-224-ack-pstore-retention-control
base=/mnt/d/capture/test-213-ack-f2fs-ro/test-213.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
cpio_tool=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-pstore-224.XXXXXX)
cd "$work"
printf '%s  %s\n' 5ca16497e530dc8a350b166a1464e0fecb5888b88947d8f06da1313a67d40171 "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out base > before.header
mkdir old new
(cd old; gzip -dc ../base/ramdisk | cpio --quiet -idm --no-absolute-filenames)
python3 -B - <<'PY'
from pathlib import Path
old = Path("old/init").read_bytes()
anchor = b"printf 'TB371FC_PSTORE_END\\n' > /dev/ttyGS0\n"
marker = b"printf '<5>TB371FC_PSTORE_CONTROL_224_d2a7149a13584bdc\\n' > /dev/kmsg\n"
assert old.count(anchor) == 1
Path("init").write_bytes(old.replace(anchor, anchor + marker))
PY
chmod 0755 init
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" base/ramdisk "$cpio_tool" ramdisk.gz --replace "init=$work/init"
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb base/dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-224.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-224.img --out after > "$dst/unpack.log"
cmp base/kernel after/kernel
cmp base/dtb after/dtb
cmp ramdisk.gz after/ramdisk
diff -u <(sed '/^ramdisk size:/d' before.header) <(sed '/^ramdisk size:/d' "$dst/unpack.log")
(cd new; gzip -dc ../after/ramdisk | cpio --quiet -idm --no-absolute-filenames)
cmp init new/init
diff -qr --no-dereference --exclude=init --exclude=dev old new
diff -u <(cd old; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort) \
    <(cd new; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort)
diff -u <(cd old; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) \
    <(cd new; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort)
test "$(stat -c %s test-224.img)" -le 104857600
install -m0644 test-224.img "$dst"
(cd "$dst"; sha256sum test-224.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
