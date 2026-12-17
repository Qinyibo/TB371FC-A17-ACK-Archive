#!/bin/bash
# Run on the Linux build host, outside the checkout.
set -euo pipefail
: "${ANDROID_BUILD_TOP:?set to AOSP17 root}"
: "${TB371FC_HOST:?set to TB371FC scripts/los23/host}"
here=$(dirname "$(realpath "$0")")
export JAVA_HOME="$ANDROID_BUILD_TOP/prebuilts/jdk/jdk21/linux-x86"
export PATH="$JAVA_HOME/bin:$ANDROID_BUILD_TOP/out/host/linux-x86/bin:$PATH"
api="$ANDROID_BUILD_TOP/prebuilts/sdk/36/public/android.jar"
mkdir classes
javac --release 11 -classpath "$api" -d classes "$TB371FC_HOST/VenusMediaCodecProbe.java" "$here/VenusSeek.java"
d8 --lib "$api" --min-api 34 --output venus.jar classes/*.class
