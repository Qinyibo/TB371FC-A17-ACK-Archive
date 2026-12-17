#!/usr/bin/env bash
# Host Bash, wired root transport. Run with music playing on the built-in speakers.
set -euo pipefail
umask 077
export LC_ALL=C
stress=0
case "$*" in
    '') ;;
    --stress) stress=1 ;;
    *) echo 'Usage: verify_tb371fc.sh [--stress]' >&2; exit 2 ;;
esac
serial=${ANDROID_SERIAL:-TB371FC-UNIT-A}
bridge=${ADB:-adb}
log=$(mktemp -d "$PWD/tb371fc-check.XXXXXXXX")
echo "Evidence: $log"
failures=0
backlight=/sys/class/backlight/panel0-backlight
original_brightness=
rotation=
restore_radio=0
restore_screen=0

device() {
    timeout 30 "$bridge" -s "$serial" shell -T "$@" | sed 's/\r$//'
}

record() {
    printf '%s\n' "$*" | tee -a "$log/results.txt"
}

fail() {
    failures=$((failures + 1))
    record "FAIL $*"
}

# A transport or read error must never count as an empty result.
match() {
    local rc
    if grep -Eq -- "$2" "$log/$1"; then
        record "PASS $3"
    else
        rc=$?
        if ((rc != 1)); then exit "$rc"; fi
        fail "$3 (see $1)"
    fi
}

reject() {
    local rc
    if grep -Eq -- "$2" "$log/$1"; then
        fail "$3 (see $1)"
    else
        rc=$?
        if ((rc != 1)); then exit "$rc"; fi
        record "PASS $3"
    fi
}

restore() {
    local rc=$?
    trap - EXIT
    if [[ -n "$original_brightness" ]]; then
        device "echo $original_brightness > $backlight/brightness" || rc=1
    fi
    if ((restore_screen)); then device input keyevent KEYCODE_WAKEUP || rc=1; fi
    if ((restore_radio)); then
        device cmd wifi set-wifi-enabled enabled || rc=1
        device svc bluetooth enable || rc=1
    fi
    case "$rotation" in
        free) device wm user-rotation free || rc=1 ;;
        lock*) device wm user-rotation lock "${rotation##* }" || rc=1 ;;
    esac
    exit "$rc"
}

[[ $(device id -u) == 0 && $(device getprop sys.boot_completed) == 1 ]] ||
    { echo 'Requires a fully booted root shell.' >&2; exit 2; }
product=$(device getprop ro.product.device)
[[ $(device getprop ro.serialno) == "$serial" && "${product,,}" == tb371fc ]] ||
    { echo 'Unexpected serial or product.' >&2; exit 2; }
trap restore EXIT
trap 'exit 130' INT TERM HUP

# This board exposes ONLINE through the observer, VBUS through ADC5,
# and net cell current through MM8013. None measures USB input amperage.
device 'cat /sys/class/power_supply/pm8150b-usb-observed/uevent /sys/class/power_supply/mm8013/uevent' > "$log/power"
device 'set -eu
cat /sys/class/power_supply/pm8150b-usb-observed/online
set -- /sys/bus/iio/devices/iio:device*/in_voltage_usb_in_v_16_label
test "$#" = 1
test "$(cat "$1")" = usb_in_v_16
cat "${1%_label}_input"' > "$log/input"
device 'cd /sys/class/power_supply/mm8013 && cat status current_now' > "$log/battery"
mapfile -t input < "$log/input"
[[ ${#input[@]} == 2 && ${input[0]} =~ ^[01]$ && ${input[1]} =~ ^[0-9]+$ ]] || exit 2
record "USB online=${input[0]} VBUS uV=${input[1]}"
if [[ ${input[0]} != 1 ]] || ((input[1] == 0)); then fail 'no live USB supply'; fi
match battery '^Charging$' 'battery charging status'
# The 6.18.65 gauge reports positive discharge. Normalize to current into the cell.
raw=$(tail -n 1 "$log/battery")
[[ "$raw" =~ ^-?[0-9]+$ ]] || exit 2
record "Net battery charge uA=$((-raw))"
if ((raw >= 0)); then fail 'battery has no net gain'; fi

test "$failures" = 0
