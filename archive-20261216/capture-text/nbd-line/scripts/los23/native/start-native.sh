if ! "$bb" grep -qw 'tb371fc.pon-bootloader=1' /proc/cmdline ||
    [ ! -r /sys/firmware/devicetree/base/soc@0/spmi@c440000/pmic@0/pon@800/mode-bootloader ]; then
    stop 'missing the measured PON return path'
fi

(
    "$bb" sleep 1200
    /bin/tb371fc-reboot
) &
start_watchdog
while :; do
    if read -r state < "$udc/state" && [ "$state" = configured ] && create_serial_node; then
        break
    fi
    "$bb" sleep 1
done

"$bb" stty -F /dev/ttyGS0 raw -echo -ixon -ixoff || stop 'CDC raw mode failed'
/bin/tb371fc-android-guard relay &
remaining=10
while [ ! -e /dev/tb371fc-relay-ready ] && [ "$remaining" -gt 0 ]; do
    "$bb" sleep 1
    remaining=$((remaining - 1))
done
[ -e /dev/tb371fc-relay-ready ] || stop 'CDC relay did not start'
remaining=20
while [ ! -r /sys/class/block/sdf/dev ] && [ "$remaining" -gt 0 ]; do
    "$bb" sleep 1
    remaining=$((remaining - 1))
done
/bin/tb371fc-android-guard prepare > /dev/kmsg 2>&1 || stop 'test storage is not read-only'
"$bb" mount -t tmpfs -o size=4600m,mode=0700 tmpfs /tb371fc-images || stop 'RAM image mount failed'
while read -r name cloud_size digest; do
    printf '<6>TB371FC_ANDROID_IMAGE_READY %s %s\n' "$name" "$cloud_size" > /dev/kmsg
    IFS= read -r size < /dev/ttyGS0 || stop "no size for $name"
    case "$size" in ''|*[!0-9]*) stop "invalid size for $name" ;; esac
    [ "${#size}" -le 10 ] && [ "$size" -gt 0 ] && [ "$size" -le 3000000000 ] ||
        stop "size out of range for $name"
    printf '<6>TB371FC_ANDROID_IMAGE_ACCEPT %s %s\n' "$name" "$size" > /dev/kmsg
    "$bb" head -c "$size" < /dev/ttyGS0 | "$bb" gunzip -c | /bin/tb371fc-sparse "/tb371fc-images/$name.raw" ||
        stop "receive failed for $name"
    printf '%s  %s\n' "$digest" "/tb371fc-images/$name.raw" | "$bb" sha256sum -c - > /dev/kmsg 2>&1 ||
        stop "hash mismatch for $name"
    printf '<6>TB371FC_ANDROID_IMAGE_OK %s\n' "$name" > /dev/kmsg
done < /tb371fc-image-list
"$bb" losetup -r /dev/loop0 /tb371fc-images/system.raw || stop 'system loop setup failed'
"$bb" losetup -r /dev/loop1 /tb371fc-images/vendor.raw || stop 'vendor loop setup failed'
"$bb" losetup /dev/loop2 /tb371fc-images/data.raw || stop 'data loop setup failed'
"$bb" umount -l /tb371fc-images || stop 'RAM image mount detach failed'
printf '<6>TB371FC_ANDROID_FIRSTSTAGE_EXEC kernel_pid=%s\n' "$$" > /dev/kmsg
write_attribute "$acm_function/console" 1
exec /bin/tb371fc-android-guard handoff 2>/dev/kmsg
