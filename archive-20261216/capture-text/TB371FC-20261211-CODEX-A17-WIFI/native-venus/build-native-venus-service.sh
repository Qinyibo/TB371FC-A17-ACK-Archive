#!/usr/bin/env bash
set -eo pipefail

src=/mnt/aosp17/aosp17-qpr2-work
capture=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/native-venus
device=$src/device/lenovo/tb371fc
test -d "$device"
test "$(git -C "$src/external/v4l2_codec2" rev-parse HEAD)" = 3eabef81d95df571c075a6007e56d41e1bcc4f86
mkdir -p "$device/venus"
install -m 0644 -t "$device/venus" "$capture/Android.bp" "$capture/service.cpp" \
    "$capture/tb371fc-codec2-venus.rc" "$capture/tb371fc-codec2-venus.xml"

cd "$src"
venv=$(mktemp -d /var/tmp/tb371fc-a17-venus-service-tools.XXXXXX)
python3 -m venv --without-pip "$venv"
export PATH="$venv/bin:$PATH"
source build/envsetup.sh
lunch tb371fc trunk_staging userdebug
m -j4 libwifi-hal-mainline tb371fc_codec2_venus
