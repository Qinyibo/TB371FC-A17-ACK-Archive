#!/system/bin/sh
set -eu
test "$(getprop ro.serialno)" = TB371FC-UNIT-A
test "$(getprop ro.boot.slot_suffix)" = _a
test "$(getprop sys.boot_completed)" = 1
base=/sys/firmware/devicetree/base/soc@0/remoteproc@17300000/glink-edge/apr
test -r "$base/service@4/dais/dai@78/reg"
grep -q '^snd_soc_qcom_sdw ' /proc/modules
test "$(sha256sum /vendor/firmware/tfa98xx_QS.cnt | cut -d' ' -f1)" = a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81
test "$(sha256sum /dev/tb371fc-qs-test/tfa.ko | cut -d' ' -f1)" = fcaa3568a14302e22298863323dcbe94e961b69ea7e604c1867721bdb87ad46c
test "$(sha256sum /dev/tb371fc-qs-test/card.ko | cut -d' ' -f1)" = 80f3b8581e4c217c722881b0039e3e3eaa764650e23f78a943029a4495ebfe96
if grep -q '^tb371fc_firstcard_listen ' /proc/modules; then
    rmmod tb371fc_firstcard_listen
fi
rmmod snd_soc_tfa98xx
insmod /dev/tb371fc-qs-test/tfa.ko fw_name=tfa98xx_QS.cnt tb371fc_probe_only=0 qs_group=1
insmod /dev/tb371fc-qs-test/card.ko qs_group=1 permit_test_pcm=1 android_media=1
cat /proc/asound/cards
cat /proc/asound/pcm
grep -E '^snd_soc_qcom_sdw |^tb371fc_firstcard_listen |^snd_soc_tfa98xx ' /proc/modules
