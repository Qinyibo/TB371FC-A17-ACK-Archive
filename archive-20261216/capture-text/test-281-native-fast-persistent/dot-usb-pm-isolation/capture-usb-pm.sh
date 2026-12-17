#!/system/bin/sh
# Diagnostic only. Start from authenticated Android ADB after stock rollback/preflight.
# On-device log survives disappearance of the ADB and CDC transport in the same boot.
set -eu
base=/data/local/tmp
case "${1:-}" in observe|hold-screen) variant="$1";; *) echo "usage: $0 observe|hold-screen" >&2; exit 2;; esac
grep -q ' /data ' /proc/mounts
test "$(id -u)" = 0
umask 077
out=$(mktemp -d "$base/tb371fc-usb-pm.XXXXXX")
trace="/sys/kernel/tracing/instances/tb371fc_usb_pm_$$"
saved=''
changed=0
pid=''
cleanup() {
    if [ "$changed" = 1 ]; then
        if [ "$saved" = null ]; then settings delete system screen_off_timeout >/dev/null 2>&1 || :
        else settings put system screen_off_timeout "$saved" >/dev/null 2>&1 || :; fi
        settings get system screen_off_timeout >> "$out/restore.txt" 2>&1 || :
    fi
    if [ -d "$trace" ]; then
        echo 0 > "$trace/tracing_on" 2>/dev/null || :
        [ -z "$pid" ] || kill "$pid" 2>/dev/null || :
        rmdir "$trace" 2>/dev/null || :
    fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
printf 'capture=%s\n' "$out"
date +%s > "$out/reference.txt"
cat /proc/sys/kernel/random/boot_id /proc/uptime >> "$out/reference.txt"
if [ "$variant" = hold-screen ]; then
    saved=$(settings get system screen_off_timeout)
    case "$saved" in null) ;; ''|*[!0-9]*) echo 'Bad original display timeout' >&2; exit 2;; esac
    printf '%s\n' "$saved" > "$out/original-timeout.txt"
    changed=1
    settings put system screen_off_timeout 120000
fi
if mkdir "$trace" 2>/dev/null; then
    echo 0 > "$trace/tracing_on"
    echo 0 > "$trace/events/enable"
    echo 256 > "$trace/buffer_size_kb" 2>/dev/null || :
    for e in power/suspend_resume power/wakeup_source_activate power/wakeup_source_deactivate; do
        if [ -w "$trace/events/$e/enable" ]; then
            echo 1 > "$trace/events/$e/enable"
            printf '%s\n' "$e" >> "$out/trace-enabled.txt"
        fi
    done
    echo 1 > "$trace/tracing_on"
    timeout 75 cat "$trace/trace_pipe" > "$out/power.trace" 2> "$out/power-trace.err" &
    pid=$!
fi
tick=0
while [ "$tick" -lt 70 ]; do
    read -r up idle < /proc/uptime
    printf 'uptime=%s ' "$up"
    for f in /sys/class/udc/*/state /sys/class/udc/*/device/power/runtime_status /sys/class/backlight/*/actual_brightness /sys/power/suspend_stats/success; do
        [ -r "$f" ] || continue
        if read -r val < "$f"; then printf '%s=%s ' "$f" "$val"; fi
    done
    printf '\n'
    tick=$((tick+1))
    sleep 1
done >> "$out/heartbeat.log"
