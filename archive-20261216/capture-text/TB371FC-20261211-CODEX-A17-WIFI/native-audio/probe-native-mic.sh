#!/system/bin/sh
set -eu
test -c /dev/snd/pcmC0D2c
tinymix -D 0 "MultiMedia2 Mixer TX_CODEC_DMA_TX_3" 1
tinymix -D 0 "TX_AIF1_CAP Mixer DEC0" 1
tinymix -D 0 "TX_DEC0 Volume" 84
tinymix -D 0 "TX DMIC MUX0" ZERO
tinymix -D 0 "TX DEC0 MUX" SWR_MIC
tinymix -D 0 "TX0 MODE" ADC_NORMAL
tinymix -D 0 "TX SMIC MUX0" ADC0
tinymix -D 0 "ADC1 Switch" 1
tinymix -D 0 "ADC1_MIXER Switch" 1
tinymix -D 0 "ADC1 Volume" 12
timeout 8 tinycap /dev/tb371fc-qs-test/mic.wav -D 0 -d 2 -c 1 -r 48000 -b 16 -p 1024 -n 4 -t 4 &
rec=$!
status=/proc/asound/card0/pcm2c/sub0/status
found=0
for attempt in $(seq 1 50); do
    if grep -q '^state: RUNNING' "$status"; then
        cat "$status"
        found=1
        break
    fi
    sleep 0.05
done
test "$found" -eq 1
tinyplay /dev/tb371fc-qs42.wav -D 0 -d 0 -p 1440 -n 4
wait "$rec"
ls -l /dev/tb371fc-qs-test/mic.wav
