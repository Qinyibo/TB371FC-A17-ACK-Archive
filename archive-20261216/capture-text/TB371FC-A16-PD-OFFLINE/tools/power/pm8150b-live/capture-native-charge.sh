#!/system/bin/sh
# Run manually on the target only after approval. Read-only, no insmod,
# debugfs mount, settings, reboot or write to sysfs.
set -eu
export LC_ALL=C
printf 'kernel=%s\n' "$(uname -r)"
printf 'board=%s\n' "$(tr '\000' ' ' </proc/device-tree/compatible 2>/dev/null || true)"
read_key() {
    [ -r "$1/$2" ] || return 0
    v="$(cat "$1/$2" 2>/dev/null)" || return 0
    printf '%s=%s\n' "$2" "$v"
}
for d in /sys/class/typec/port[0-9]*; do
    [ -d "$d" ] || continue
    printf '[typec/%s]\n' "${d##*/}"
    for k in power_role data_role power_operation_mode orientation; do read_key "$d" "$k"; done
done
for d in /sys/class/power_supply/*; do
    [ -d "$d" ] || continue
    printf '[supply/%s]\n' "${d##*/}"
    for k in type online present status usb_type real_type pd_active voltage_now current_now voltage_max current_max input_current_limit constant_charge_current_max constant_charge_voltage_max capacity temp charge_now cp_switcher_en cp_die_temp cp_input_current_now; do
        read_key "$d" "$k"
    done
done
