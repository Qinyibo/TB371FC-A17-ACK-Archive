set -eu
tinyplay /dev/tb371fc-qs42.wav -D 0 -d 0 -p 1024 -n 4 &
play=$!
status=/proc/asound/card0/pcm0p/sub0/status
for iteration in $(seq 1 40); do
    if ! kill -0 "$play"; then break; fi
    if grep -q '^state: RUNNING' "$status"; then
        cat "$status"
        cat /proc/asound/card0/pcm0p/sub0/hw_params
        break
    fi
    sleep 0.05
done
wait "$play"