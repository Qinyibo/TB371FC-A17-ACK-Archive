set -eu
export JAVA_HOME="$A/prebuilts/jdk/jdk21/linux-x86"
export PATH="$JAVA_HOME/bin:$H:$PATH"
api="$A/prebuilts/sdk/36/public/android.jar"
mkdir classes
javac --release 11 -classpath "$api" -d classes "$HOSTR/VenusMediaCodecProbe.java" EncoderList.java
d8 --lib "$api" --min-api 34 --output probe.jar classes/*.class
cp probe.jar EncoderList.java "$VCENC/"
sha256sum probe.jar "$HOSTR/VenusMediaCodecProbe.java"
