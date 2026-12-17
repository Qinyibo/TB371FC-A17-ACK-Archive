#!/usr/bin/env bash
set -eu
JDK=/mnt/aosp17/aosp17-qpr2-work/prebuilts/jdk/jdk21/linux-x86/bin
D8=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin/d8
ANDROID_JAR=/mnt/d/capture/test-281-native-fast-persistent/dot-usb-r2-live/jelly-link-fix/sdk/platforms/android-36/android.jar
BASE=/mnt/d/capture/TB371FC-20261216-OpenCode/MEDIA32/mpprobe
export PATH="$JDK:$PATH"
"$D8" --min-api 33 --lib "$ANDROID_JAR" --output "$BASE/dex" "$BASE/classes/MediaPlayerProbe.class"
cd "$BASE/dex"
zip -q -j probe.jar classes.dex
ls -l probe.jar
