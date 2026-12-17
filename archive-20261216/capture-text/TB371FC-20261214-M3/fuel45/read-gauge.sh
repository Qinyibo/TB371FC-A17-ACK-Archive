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
battery=/sys/class/power_supply/mm8013
test \"\$(basename \"\$(readlink -f \$battery/device)\")\" = \"3-0055\"
base=/sys/kernel/debug/regmap/3-0055
cat \"\$base/range\"
test \"\$(cat \"\$base/range\")\" = 0-68
cat /proc/uptime
for addr in 0a 14 2c; do
 row=\$(dd if=\"\$base/registers\" bs=9 skip=\$((0x\$addr)) count=1)
 echo \"\$row\"
 test \"\${row%: *}\" = \"\$addr\"
 test \"\${row#*: }\" != XXXX
done
umount /sys/kernel/debug
cat \"\$battery\"/{status,capacity,current_now,charge_now,voltage_now}
dumpsys battery |grep -E \"status:|level:|USB powered|current now|voltage:|Charge counter\"
cat /sys/class/drm/card0-DSI-1/dpms"; echo "parent $origmnt"; grep " /sys " /proc/self/mountinfo
