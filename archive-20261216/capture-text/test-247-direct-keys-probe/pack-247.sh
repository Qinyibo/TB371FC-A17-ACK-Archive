#!/usr/bin/env bash
set -euo pipefail
capture=/mnt/d/capture/test-247-direct-keys-probe
base=/mnt/d/capture/test-245-ack-dual-panel-modes/test-245.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-247-keys.XXXXXX)
printf 'ext4 staging: %s\n' "$work"
cd "$work"
printf '%s  %s\n' 010e365a38098005f13ce42760fa0270cdd6b90b1fe4b86acb268256aa3d9929 "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out old > before.header
dtc -q -I dtb -O dts old/dtb -o base.dts
cat base.dts "$capture/tb371fc-pm8150-keys.dtsi" > keys.dts
dtc -q -I dts -O dtb keys.dts -o keys.dtb
for path in old/dtb keys.dtb; do
    dtc -q -s -I dtb -O dts "$path" -o "${path##*/}.sorted.dts"
done
[[ "$(fdtget -tx old/dtb /soc@0/spmi@c440000 interrupts-extended)" == "$(fdtget -tx keys.dtb /soc@0/spmi@c440000 interrupts-extended)" ]]
test "$(fdtget -tu keys.dtb /soc@0/spmi@c440000/pmic@0/pon@800/pwrkey linux,code)" = 116
test "$(fdtget -tu keys.dtb /soc@0/spmi@c440000/pmic@0/pon@800/resin linux,code)" = 114
test "$(fdtget -tu keys.dtb /gpio-keys/key-vol-up linux,code)" = 115
if diff -u dtb.sorted.dts keys.dtb.sorted.dts > keys.diff; then
    printf 'DTB has no semantic changes\n' >&2
    exit 1
else
    test "$?" = 1
fi
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel old/kernel --dtb keys.dtb --ramdisk old/ramdisk --cmdline "$cmdline" --output test-247.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-247.img --out new > after.header
diff -u <(sed '/^dtb size:/d' before.header) <(sed '/^dtb size:/d' after.header)
cmp old/kernel new/kernel
cmp old/ramdisk new/ramdisk
cmp keys.dtb new/dtb
test "$(stat -c %s test-247.img)" -le 104857600
install -m0644 test-247.img keys.dtb keys.diff after.header "$capture/"
(cd "$capture"; sha256sum test-247.img keys.dtb > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
