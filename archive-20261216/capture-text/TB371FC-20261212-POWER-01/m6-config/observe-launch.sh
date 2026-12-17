set -eu
cpu=/sys/devices/system/cpu/cpufreq
gpu=/sys/class/devfreq/3d00000.gpu
capture() {
    read stamp rest < /proc/uptime
    read small < "$cpu/policy0/scaling_min_freq"
    read big < "$cpu/policy4/scaling_min_freq"
    read prime < "$cpu/policy7/scaling_min_freq"
    read graphics < "$gpu/min_freq"
    now="$small $big $prime $graphics"
    if [ "$prev" != "$now" ]; then echo "$stamp $now"; prev="$now"; fi
}
prev=
capture
start=${stamp%.*}
end=$((start+3))
am start -W -a android.settings.SETTINGS &
launcher=$!
while [ "${stamp%.*}" -lt "$end" ]; do capture; done
wait "$launcher"
echo "end $stamp $prev"
