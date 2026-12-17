#!/system/bin/sh
set -eu; test "$(getprop ro.serialno)" = TB371FC-UNIT-A; test "$(cat /sys/class/drm/card0-DSI-1/dpms)" = Off; export origmnt=$(readlink /proc/self/ns/mnt); unshare -m /system/bin/sh -c "set -eu
test \"\$origmnt\" != \"\$(readlink /proc/self/ns/mnt)\"
mount -t sysfs -o private sysfs /sys
test \"\$(grep \" /sys \" /proc/self/mountinfo |cut -d\" \" -f7)\" = \"-\"
echo \"private \$(readlink /proc/self/ns/mnt)\"
grep \" /sys \" /proc/self/mountinfo
test ! -e /sys/kernel/debug/regmap
mount -t debugfs -o ro,nosuid,nodev,noexec debugfs /sys/kernel/debug
grep -F \" /sys/kernel/debug ro,\" /proc/self/mountinfo
ls -d /sys/kernel/debug/regmap/0-02*
base=/sys/kernel/debug/regmap/0-02
test \"\$(cat \"\$base/range\")\" = 0-ffff
test \"\$(readlink -f /sys/bus/spmi/devices/0-02/of_node)\" = /sys/firmware/devicetree/base/soc@0/spmi@c440000/pmic@2
cat /proc/sys/kernel/random/boot_id /proc/uptime
for addr in 1004 1006 1007 100b 100d 1010 1042 1043 10a2 110b 1310; do
 row=\$(dd if=\"\$base/registers\" bs=9 skip=\$((0x\$addr)) count=1)
 echo \"\$row\"
 test \"\${row%: *}\" = \"\$addr\"
 test \"\${row#*: }\" != XX
 if test \"\$addr\" = 1004; then test \"\$row\" = \"1004: 02\"; fi
done
umount /sys/kernel/debug
cat /sys/class/power_supply/mm8013/{capacity,status,current_now,charge_now,temp,voltage_now} /sys/bus/iio/devices/iio:device0/in_voltage_usb_in_{i,v_16}_input /sys/class/power_supply/smb1396-cp/online
cat /sys/class/drm/card0-DSI-1/dpms"; echo "parent $origmnt"; grep " /sys " /proc/self/mountinfo
