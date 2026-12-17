printf '%s\n' 'BACKLIGHTS'
ls -lZ /sys/class/backlight
for x in /sys/class/backlight/*; do
    [ -d "$x" ] || continue
    printf 'class=%s target=' "$x"
    readlink -f "$x"
    ls -lZ "$x/brightness" "$x/actual_brightness" "$x/max_brightness"
    printf 'brightness='; cat "$x/brightness"
    printf 'actual='; cat "$x/actual_brightness"
    printf 'max='; cat "$x/max_brightness"
done
printf '%s\n' 'I2C'
for x in /sys/bus/i2c/devices/*-0011; do
    [ -d "$x" ] || continue
    printf 'client=%s driver=' "$x"
    readlink -f "$x/driver"
    printf 'of_node='
    readlink -f "$x/of_node"
    ls -ld "$x"/backlight/*
done
printf '%s\n' 'MATCHED_DRIVER'
ls -l /sys/bus/i2c/drivers/tb371fc-ktz8866
cat /sys/kernel/debug/devices_deferred 2>/dev/null | grep -Ei 'backlight|ktz|0011' || :
dmesg | grep -Ei 'ktz|backlight|0011|hal_light' | tail -45
printf '%s\n' 'PDB PATH'
getprop ro.frp.pst
ls -ldZ /dev/block/bootdevice /dev/block/bootdevice/by-name
ls -lZ /dev/block/bootdevice/by-name/frp
pdb=$(readlink -f /dev/block/bootdevice/by-name/frp)
if [ -n "$pdb" ] && [ -b "$pdb" ]; then
    ls -lZ "$pdb"
    case "$pdb" in
        /dev/block/loop*) cat "/sys/class/block/$(basename "$pdb")/loop/backing_file" 2>/dev/null || : ;;
    esac
fi
