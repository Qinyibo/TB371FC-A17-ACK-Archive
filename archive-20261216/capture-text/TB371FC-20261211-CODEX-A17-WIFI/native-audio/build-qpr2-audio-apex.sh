#!/usr/bin/env bash
set -eo pipefail

src=/mnt/aosp17/aosp17-qpr2-work
inputs=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/native-audio
patchset="$inputs/0001-wire-tb371fc-aidl-primary-routes.patch"
cd "$src"
git apply --check "$patchset"
product=device/lenovo/tb371fc/tb371fc.mk
if grep -q 'tb371fc_audio' "$product"; then
    echo 'TB371FC audio configuration unexpectedly present' >&2
    exit 1
fi
git apply "$patchset"
printf '\n$(call soong_config_set,tb371fc_audio,board_routes,true)\n' >> "$product"

venv=$(mktemp -d /var/tmp/tb371fc-a17-audio-tools.XXXXXX)
python3 -m venv --without-pip "$venv"
export PATH="$venv/bin:$PATH"
source build/envsetup.sh
lunch tb371fc trunk_staging userdebug
m -j4 com.android.hardware.audio webview
