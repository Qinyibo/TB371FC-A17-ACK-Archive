if ! "$bb" grep -qw 'tb371fc.pon-bootloader=1' /proc/cmdline ||
    [ ! -r /sys/firmware/devicetree/base/soc@0/spmi@c440000/pmic@0/pon@800/mode-bootloader ]; then
    stop 'first-stage Android test requires the measured PON return path'
fi

(
    "$bb" sleep 140
    /bin/tb371fc-reboot
) &
start_watchdog

while :; do
    if read -r state < "$udc/state" && [ "$state" = configured ] && create_serial_node; then
        "$bb" stty -F /dev/ttyGS0 raw -echo || stop 'could not set CDC raw mode'
        /bin/tb371fc-android-guard relay &
        remaining=5
        while [ ! -e /dev/tb371fc-relay-ready ] && [ "$remaining" -gt 0 ]; do
            "$bb" sleep 1
            remaining=$((remaining - 1))
        done
        [ -e /dev/tb371fc-relay-ready ] || stop 'Android CDC relay did not start'
        printf '<6>TB371FC_ANDROID_NATIVE_BOOT %s\n' "$("$bb" uname -r)" > /dev/kmsg
        remaining=20
        while [ ! -r /sys/class/block/sdf/dev ] && [ "$remaining" -gt 0 ]; do
            "$bb" sleep 1
            remaining=$((remaining - 1))
        done
        if ! /bin/tb371fc-android-guard prepare > /dev/kmsg 2>&1; then
            printf '<3>TB371FC_ANDROID_FIRSTSTAGE_PREPARE_FAIL\n' > /dev/kmsg
            stop 'Android test storage setup failed'
        fi
        printf '<6>TB371FC_ANDROID_FIRSTSTAGE_EXEC kernel_pid=%s\n' "$$" > /dev/kmsg
        exec /bin/tb371fc-android-guard handoff 2>/dev/kmsg
    fi
    "$bb" sleep 1
done
