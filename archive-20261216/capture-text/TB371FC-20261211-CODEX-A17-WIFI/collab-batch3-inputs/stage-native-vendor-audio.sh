#!/usr/bin/env bash
set -euo pipefail

stage=${1:?Pass the native vendor stage}
apex=${2:?Pass the rebuilt A17 audio APEX}
capture=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
policy="$capture/native-audio/policy-qpr2"
case "$(realpath -- "$stage")" in
    /var/tmp/tb371fc-native-vendor.*/vendor) ;;
    *) echo 'Expected an isolated native vendor stage' >&2; exit 1 ;;
esac
test ! -e "$stage/bin/tb371fc-autoconfig.sh"
test -f "$stage/apex/com.android.hardware.audio.apex"
test -f "$apex"

host=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin
contents=$("$host/deapexer" --debugfs_path "$host/debugfs" --fsckerofs_path "$host/fsck.erofs" list "$apex")
grep -Fx 'bin/hw/android.hardware.audio.service-aidl.tb371fc' <<< "$contents"
if grep -Fx 'bin/hw/android.hardware.audio.service-aidl.example' <<< "$contents"; then
    echo 'Obsolete core audio service remains in the candidate APEX' >&2
    exit 1
fi
grep -Fx 'etc/android.hardware.audio.service-aidl.tb371fc.rc' <<< "$contents"

policy_names=(audio_policy_configuration.xml primary_audio_policy_configuration.xml
    r_submix_audio_policy_configuration.xml bluetooth_audio_policy_configuration_7_0.xml
    usb_audio_policy_configuration.xml audio_policy_volumes.xml default_volume_tables.xml
    surround_sound_configuration_5_0.xml)
for file in "${policy_names[@]}"; do
    install -m 0644 "$policy/$file" "$stage/etc/$file"
done
install -m 0644 "$capture/native-audio/mixer_paths_tb371fc.xml" "$stage/etc/"
install -m 0644 "$capture/native-audio/tb371fc-audio-usb-vintf.xml" "$stage/etc/vintf/manifest/"
install -m 0644 -T "$apex" "$stage/apex/com.android.hardware.audio.apex"

for obsolete in etc/init/init.tb371fc.audio.rc lib/modules/snd-soc-tfa98xx.ko \
    lib/modules/tb371fc_firstcard_listen.ko lib/hw/audio.primary.kona.so; do
    test -f "$stage/$obsolete" || test -L "$stage/$obsolete"
    rm -- "$stage/$obsolete"
    printf 'removed %s\n' "$obsolete"
done
xmllint --nonet --xinclude --noout --schema \
    /mnt/aosp17/aosp17-qpr2-work/hardware/interfaces/audio/aidl/default/config/audioPolicy/audio_policy_configuration.xsd \
    "$stage/etc/audio_policy_configuration.xml"
bash "$capture/collab-batch3-inputs/check-native-vendor-stage-labels.sh" "$stage"
