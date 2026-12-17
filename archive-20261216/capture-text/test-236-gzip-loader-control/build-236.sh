#!/bin/bash
set -euo pipefail
out=/mnt/d/capture/test-236-gzip-loader-control
base=/mnt/d/capture/test-234-vendor-native-misc/test-234.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
w=$(mktemp -d)
trap 'rm -rf -- "$w"' EXIT
cd "$w"
printf '%s  %s\n' eaa701d4667c0ff13a8006729dfc2c4ff13e2250ac5a1c7015abeda31ca09e62 "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out base > before.header
gzip -n -6 -c base/kernel > Image.gz
gzip -t Image.gz
gzip -dc Image.gz | cmp base/kernel -
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel Image.gz --dtb base/dtb --ramdisk base/ramdisk --cmdline "$cmdline" --output test-236.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-236.img --out after > after.header
diff -u <(sed '/^kernel_size:/d' before.header) <(sed '/^kernel_size:/d' after.header)
cmp base/dtb after/dtb
cmp base/ramdisk after/ramdisk
gzip -dc after/kernel | cmp base/kernel -
test "$(stat -c %s test-236.img)" -le 100663296
install -m0644 test-236.img after.header "$out/"
(cd "$out"; sha256sum test-236.img > boot.sha256; sha256sum -c boot.sha256; cat boot.sha256)
