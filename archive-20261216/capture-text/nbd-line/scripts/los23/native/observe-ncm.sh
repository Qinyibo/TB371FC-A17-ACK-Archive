# Sample the last image while the existing CDC relay is still active.
observe_ncm()
{
    ncm_previous=
    watchdog_previous=
    stall_reported=
    while :; do
        stats=$("$bb" awk -v iface="$ncm_iface:" '
            FILENAME == "/proc/net/dev" && $1 == iface {
                printf "rx=%s errors=%s dropped=%s ", $2, $4, $5
            }
            FILENAME == "/proc/net/tcp" && $2 ~ /:0E84$/ && ($4 == "01" || $4 == "08") {
                printf "tcp_state=%s tcp_queue=%s ", $4, $5
            }
            FILENAME == "/proc/meminfo" && $1 ~ /^(MemAvailable|Shmem|Dirty):$/ {
                printf "%s%s%s ", $1, $2, $3
            }
        ' /proc/net/dev /proc/net/tcp /proc/meminfo)
        read -r watchdog_state < /sys/class/watchdog/watchdog0/state || watchdog_state=unknown
        read -r watchdog_timeout < /sys/class/watchdog/watchdog0/timeout || watchdog_timeout=unknown
        printf '<6>TB371FC_NATIVE_NCM_OBSERVE image=%s %swatchdog=%s timeout=%s\n' \
            "$1" "$stats" "$watchdog_state" "$watchdog_timeout" > /dev/kmsg
        if [ -n "$watchdog_trace" ]; then
            latest=$("$bb" awk '/watchdog_ping:/ { ping=$0 } END { print ping }' "$watchdog_trace/trace")
            if [ -n "$latest" ] && [ "$latest" != "$watchdog_previous" ]; then
                printf '<6>TB371FC_NATIVE_WATCHDOG_PING %s\n' "$latest" > /dev/kmsg
                watchdog_previous=$latest
            fi
        fi
        rx=${stats%% *}
        if [ "$rx" = "$ncm_previous" ]; then
            if [ -z "$stall_reported" ]; then
                printf '<6>TB371FC_NATIVE_NCM_STALL image=%s %s\n' "$1" "$rx" > /dev/kmsg
                printf 'w\n' > /proc/sysrq-trigger
                stall_reported=1
            fi
        else
            stall_reported=
        fi
        ncm_previous=$rx
        "$bb" sleep 5
    done
}

watchdog_trace=
trace_mount=/sys/kernel/tracing
trace_instance=$trace_mount/instances/tb371fc-ncm
if "$bb" mount -t tracefs tracefs "$trace_mount"; then
    if "$bb" mkdir "$trace_instance" &&
        printf '4\n' > "$trace_instance/buffer_size_kb" &&
        printf '1\n' > "$trace_instance/events/watchdog/watchdog_ping/enable"; then
        watchdog_trace=$trace_instance
    fi
fi
printf '<6>TB371FC_NATIVE_WATCHDOG_TRACE path=%s\n' "${watchdog_trace:-unavailable}" > /dev/kmsg
