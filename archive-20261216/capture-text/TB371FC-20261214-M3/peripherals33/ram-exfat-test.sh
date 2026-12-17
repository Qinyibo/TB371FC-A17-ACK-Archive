set -eu
test "$(getprop ro.serialno)" = TB371FC-UNIT-A
test "$(getprop ro.product.device)" = tb371fc
test "$(getprop sys.boot_completed)" = 1
test "$(cat /sys/class/drm/card0-DSI-1/dpms)" = Off
grep "^tmpfs /dev tmpfs rw," /proc/mounts
test -x /system/bin/mkfs.exfat
test -x /system/bin/fsck.exfat
sha256sum /system/bin/mkfs.exfat /system/bin/fsck.exfat
umask 077
lab=$(mktemp -d /dev/tb371fc-exfat.XXXXXXXX)
case "$lab" in /dev/tb371fc-exfat.????????) ;; *) exit 97 ;; esac
cd "$lab"
cleanup() { rm -f ./blank.img ./sample.img; cd /; rmdir "$lab"; }
trap cleanup EXIT
trap "exit 2" INT HUP TERM
truncate -s 67108864 ./sample.img
truncate -s 1048576 ./blank.img
test -f ./sample.img
test ! -L ./sample.img
test "$(stat -c %s ./sample.img)" = 67108864
test -f ./blank.img
test ! -L ./blank.img
/system/bin/mkfs.exfat -n External ./sample.img
old=$(sha256sum ./sample.img)
echo "$old"
/system/bin/fsck.exfat -n ./sample.img
test "$(sha256sum ./sample.img)" = "$old"
echo "fsck -n same bytes"
if /system/bin/fsck.exfat -n ./blank.img; then echo "invalid image accepted"; exit 1;else rc=$?;fi
echo "blank-image status=$rc"
test "$rc" -gt 0
test "$rc" -lt 16
cat /sys/class/drm/card0-DSI-1/dpms
cleanup
trap - EXIT
test ! -e "$lab"
echo "removed RAM sample"
