#!/usr/bin/env bash
set -euo pipefail
w=/var/tmp/tb371fc-sync-1207-build
printf 'Existing target machine module inputs\n'
sha256sum "$w/audio-qs/card-mod/tb371fc_firstcard_listen.c" "$w/audio-qs/card-mod/tb371fc_firstcard_listen.ko"
modinfo "$w/audio-qs/card-mod/tb371fc_firstcard_listen.ko" | grep -E 'vermagic|depends'
grep -n 'qcom_snd_sdw_' "$w/out/Module.symvers"
printf 'TFA sources\n'
find "$w"/audio-qs "$w"/modules/tfa /mnt/aosp17/aosp17-qpr2-work/device/lenovo/tb371fc -name tfa98xx.c -print -exec sha256sum {} \;