set -eu
expected="$1"
read -r current < /proc/sys/kernel/random/boot_id
[ "$current" = "$expected" ] && [ "$(getprop ro.boot.slot_suffix)" = _a ]
case "$(cat /sys/class/block/loop6/loop/backing_file)" in
    /tb371fc-test-data.img|'/tb371fc-test-data.img (deleted)') ;;
    *) exit 2 ;;
esac
base=/dev/block/bootdevice
names=$base/by-name
path=$names/frp
[ "$(getprop ro.frp.pst)" = "$path" ]
[ -d "$base" ] && [ ! -L "$base" ] && [ -d "$names" ] && [ ! -L "$names" ]
[ "$(ls -A "$base")" = by-name ] && [ "$(ls -A "$names")" = frp ] && [ -L "$path" ]
device=$(readlink -f "$path")
case "$device" in /dev/block/loop[0-9]*) ;; *) exit 2 ;; esac
[ -b "$device" ] && [ "$(stat -c '%a:%u:%g' "$device")" = 660:0:1000 ]
backing=$(cat "/sys/class/block/$(basename "$device")/loop/backing_file")
case "$backing" in /data/local/tmp/tb371fc-pdb.*/pdb-test.raw) ;; *) exit 2 ;; esac
[ "$(stat -c '%a:%u:%g' "$base")" = 700:0:0 ]
[ "$(stat -c '%a:%u:%g' "$names")" = 700:0:0 ]
chown 0:1000 "$names" "$base"
chmod 0710 "$names" "$base"
[ "$(stat -c '%a:%u:%g' "$names")" = 710:0:1000 ]
[ "$(stat -c '%a:%u:%g' "$base")" = 710:0:1000 ]
printf 'PDB_SCRATCH_TRAVERSE boot=%s device=%s backing=%s\n' "$current" "$device" "$backing"
printf 'uptime='; cat /proc/uptime
