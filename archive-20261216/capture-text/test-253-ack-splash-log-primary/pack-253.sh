#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/test-253-ack-splash-log-primary
base=/mnt/d/capture/test-251-ack-splash-read/test-251.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
cd "$(mktemp -d /var/tmp/tb371fc-252-splash.XXXXXX)"
printf '%s  %s\n' a569933e99437d0860daa46fb8e94cf647f54e7527621368c9ff2e69673d988d "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out old > before.header
cmdline=$(sed -n 's/^command line args: //p' before.header)
[[ $cmdline == *" raid=noautodetect "* && $cmdline != *log_buf_len=* ]]
grep -Fx CONFIG_BLK_DEV_MD=m /var/tmp/tb371fc-222-fbe-quota.kgMWlt/.config
new_cmdline=${cmdline/ raid=noautodetect / log_buf_len=4M }
test "${#new_cmdline}" -lt 512
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel old/kernel --dtb old/dtb --ramdisk old/ramdisk --cmdline "$new_cmdline" --output test-253.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-253.img --out new > after.header
diff -u <(sed '/^\(additional \)\?command line args:/d' before.header) <(sed '/^\(additional \)\?command line args:/d' after.header)
head_cmd=$(sed -n 's/^command line args: //p' after.header)
extra_cmd=$(sed -n 's/^additional command line args: //p' after.header)
test "$head_cmd$extra_cmd" = "$new_cmdline"
for part in kernel ramdisk dtb; do cmp "old/$part" "new/$part"; done
test "$(stat -c %s test-253.img)" -lt 104857600
install -m0644 test-253.img after.header "$d/"
(cd "$d"; sha256sum test-253.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
