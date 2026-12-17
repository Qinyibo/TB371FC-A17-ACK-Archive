#!/system/bin/sh
set -eu

test "$(getprop sys.boot_completed)" = 1
test -c /dev/snd/pcmC0D0p
tinymix -D 0 'PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1'
tinyplay /dev/tb371fc-qs-test/silent-stereo-48k.wav -D 0 -d 0 -p 1024 -n 4 &
play_pid=$!
params=/proc/asound/card0/pcm0p/sub0/hw_params
for attempt in $(seq 1 300); do
    if ! kill -0 "$play_pid"; then
        break
    fi
    if grep -Eq '^channels:[[:space:]]+2$' "$params"; then
        cat "$params"
        cat /proc/asound/card0/pcm0p/sub0/status
        break
    fi
done
wait "$play_pid"
