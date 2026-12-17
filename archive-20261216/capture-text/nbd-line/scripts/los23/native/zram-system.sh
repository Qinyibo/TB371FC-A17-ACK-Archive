# Reserve the original zram0 for Android and keep loop0 as the system mount source.
read -r system_zram_id < /sys/class/zram-control/hot_add ||
    abort_transfer 'could not allocate a dedicated system zram device'
case "$system_zram_id" in
    ''|0|*[!0-9]*) abort_transfer 'unexpected system zram device number' ;;
esac
system_zram_sysfs=/sys/block/zram$system_zram_id
IFS=: read -r system_zram_major system_zram_minor < "$system_zram_sysfs/dev" ||
    abort_transfer 'could not read the system zram device number'
system_zram=/dev/tb371fc-system-zram
"$bb" mknod -m 0600 "$system_zram" b "$system_zram_major" "$system_zram_minor" ||
    abort_transfer 'could not create the system zram device node'
printf '%s\n' "$system_zram_size" > "$system_zram_sysfs/disksize" ||
    abort_transfer 'could not set the system zram size'
read -r actual_size < "$system_zram_sysfs/disksize"
[ "$actual_size" = "$system_zram_size" ] || abort_transfer 'system zram size mismatch'
log "system zram allocation id=$system_zram_id logical_bytes=$actual_size"
