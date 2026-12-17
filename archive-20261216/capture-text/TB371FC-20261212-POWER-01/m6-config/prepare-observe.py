from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text().replace('stress=0','stress=0\nobserve=0',1).replace('    --stress) stress=1 ;;','    --stress) stress=1 ;;\n    --observe) observe=1 ;;').replace('[--stress]', '[--stress|--observe]')
start=s.index('check_faults() {')
end=s.index('device cat /proc/self/mountinfo', start)
s=s[:start]+r'''tombstones() {
    device 'find /data/tombstones -type f -exec stat -c "%n %i %s %y" {} +' | sort
}

start_fault_window() {
    boot=$(device cat /proc/sys/kernel/random/boot_id)
    stamp=$(device date +%s.%6N)
    [[ -n "$boot" && "$stamp" =~ ^[0-9]+\.[0-9]{6}$ ]] || exit 2
    tombstones > "$log/initial.tombstones"
    device dmesg > "$log/initial.dmesg"
    [[ -s "$log/initial.dmesg" ]] || exit 2
}

finish_fault_window() {
    [[ $(device cat /proc/sys/kernel/random/boot_id) == "$boot" ]] ||
        { echo "Boot changed during fault window" >&2; exit 1; }
    tombstones > "$log/final.tombstones"
    comm -13 "$log/initial.tombstones" "$log/final.tombstones" > "$log/new.tombstones"
    device logcat -d -b crash -T "$stamp" -v epoch -v usec > "$log/new.crash"
    device dmesg > "$log/final.dmesg"
    # Reject an overrun instead of treating a truncated ring as clean.
    local n
    n=$(wc -l < "$log/initial.dmesg")
    if head -n "$n" "$log/final.dmesg" | cmp "$log/initial.dmesg" -; then
        tail -n "+$((n+1))" "$log/final.dmesg" > "$log/new.dmesg"
        reject new.dmesg 'Call [Tt]race:|BUG[: ]|exited with status|Kernel panic|watchdog:.*lockup' 'no new kernel or init errors'
    else
        fail 'kernel ring changed or wrapped'
    fi
    reject new.tombstones '[^[:space:]]' 'no new or replaced tombstones'
    reject new.crash '[^[:space:]]' 'no new crash records'
}

record 'L1: system integrity'
start_fault_window
''' + s[end:]
s=s.replace("device cat /proc/self/mountinfo","device cat /proc/1/mountinfo")
s=s.replace("record 'L2: hardware'",r'''# No screen, radio or persistent setting changes in this mode.
# The CPU probe only uses a temporary directory under /dev.
if ((observe)); then
    device cat /sys/kernel/debug/wakeup_sources > "$log/wakeup_sources"
    device cat /sys/power/suspend_stats/success /sys/power/suspend_stats/fail > "$log/suspend"
    finish_fault_window
    record "Observation failures: $failures"
    exit "$((failures != 0))"
fi

record 'L2: hardware' ''').replace("hardware' \n","hardware'\n")
s=s.replace('    check_faults final\n','').replace('record "Failures: $failures"', 'finish_fault_window\nrecord "Failures: $failures"')
p.write_text(s)
