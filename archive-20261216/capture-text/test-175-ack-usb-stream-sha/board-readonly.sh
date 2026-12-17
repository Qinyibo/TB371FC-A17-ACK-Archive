set -eu
test "$(id -u)" = 0
test "$(getprop ro.adb.secure)" = 1
test "$(getprop sys.boot_completed)" = 1
test "$(cat /sys/block/loop0/loop/backing_file)" = /system.raw
test "$(cat /sys/block/loop1/loop/backing_file)" = /vendor.raw
cat /proc/sys/kernel/random/boot_id /proc/uptime
uname -r
getenforce
for service in zygote zygote_secondary surfaceflinger wpa_supplicant; do printf '%s=%s\n' "$service" "$(getprop "init.svc.$service")"; done
pidof system_server surfaceflinger
printf 'userdata/status: '
getprop ro.crypto.state
for f in /sys/class/block/mmcblk*; do [ ! -e "$f" ] || printf 'sd-node=%s\n' "$f"; done
for part in boot_a userdata metadata; do
    node=
    for entry in /sys/class/block/sd*/uevent; do
        if grep -Fxq "PARTNAME=$part" "$entry"; then
            test -z "$node"
            disk=$(dirname "$entry")
            test "$(cat "$disk/ro")" = 1
            node=/dev/block/$(basename "$disk")
        fi
    done
    test -b "$node"
    size=$(blockdev --getsize64 "$node")
    printf '%s %s %s ro\n' "$part" "$node" "$size"
    if [ "$part" = boot_a ]; then
        test "$size" = 100663296
        sha256sum "$node"
    fi
done
