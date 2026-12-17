#!/usr/bin/env bash
set -euo pipefail

src=/mnt/aosp17/aosp17-qpr2-work
inputs=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/native-audio
generic=$src/frameworks/av/services/audiopolicy/config
schema=$src/hardware/interfaces/audio/aidl/default/config/audioPolicy/audio_policy_configuration.xsd
dest=${1:?Pass a new output directory}
mkdir "$dest"
install -m 0644 -t "$dest" "$inputs/audio_policy_configuration.xml" \
    "$inputs/primary_audio_policy_configuration.xml" "$inputs/audio_policy_volumes.xml" \
    "$inputs/default_volume_tables.xml" "$inputs/surround_sound_configuration_5_0.xml"
for config in r_submix_audio_policy_configuration.xml bluetooth_audio_policy_configuration_7_0.xml \
    usb_audio_policy_configuration.xml; do
    # The AIDL policy schema uses unnamed profiles. Preserve the source comments and paths.
    sed -E 's/(<profile) name=""/\1/g' "$generic/$config" > "$dest/$config"
done
xmllint --nonet --xinclude --noout --schema "$schema" "$dest/audio_policy_configuration.xml"
sha256sum "$dest"/*.xml
