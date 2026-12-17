#!/system/bin/sh
set -eu

base=/sys/class/power_supply
read_supply() {
    node=$1
    shift
    printf '%s ' "${node##*/}"
    for prop in "$@"; do
        if [ -r "$node/$prop" ]; then
            IFS= read -r value < "$node/$prop"
            printf '%s=%s ' "$prop" "$value"
        else
            printf '%s=absent ' "$prop"
        fi
    done
    printf '\n'
}

count=0
while [ "$count" -lt 300 ]; do
    read -r ticks rest < /proc/uptime
    printf 'uptime=%s\n' "$ticks"
    read_supply "$base/mm8013" status current_now voltage_now capacity temp
    read_supply "$base/pm8150b-usb" online status usb_type current_max current_now voltage_now
    read_supply "$base/tcpm-source-psy-c440000.spmi:pmic@2:typec@1500" online usb_type current_now voltage_now
    read_supply "$base/smb1396-cp" online status current_max voltage_now
    count=$((count + 1))
    sleep 1
done