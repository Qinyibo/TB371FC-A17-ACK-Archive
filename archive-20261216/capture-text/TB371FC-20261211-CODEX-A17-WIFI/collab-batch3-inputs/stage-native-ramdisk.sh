#!/usr/bin/env bash
set -euo pipefail

capture=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
inputs=/var/tmp/tb371fc-a17-qs-boot.66pltp/root
aosp=/mnt/aosp17/aosp17-qpr2-work/out/target/product/tb371fc/ramdisk
kernel=/var/tmp/tb371fc-sync-1207-build/out
audio="$capture/native-audio"
qs_firmware=${1:?Pass the verified QS calibration firmware}
release=$(cat "$kernel/include/config/kernel.release")
test "$release" = 6.18.65-tb371fc-android16-firststage
printf '%s  %s\n' ddba36e4fc7840a71bbab7ff05f0564cee118e4ae15b9a2974c638b1f96acdb3 "$aosp/init" | sha256sum -c
printf '%s  %s\n' a3f641609cbb617ea2c3169e5a9edc6c04f89a342e99fd96dacc44f216cdfa81 "$qs_firmware" | sha256sum -c

work=$(mktemp -d /var/tmp/tb371fc-native-ramdisk.XXXXXX)
out="$work/root"
modules="$out/lib/modules/$release"
printf 'native_ramdisk=%s\n' "$out"
mkdir -p "$modules" "$out/lib/firmware"
install -m 0755 "$aosp/init" "$out/init"
head -n 4 "$inputs/fstab.tb371fc" > "$out/fstab.tb371fc"
test "$(wc -l < "$out/fstab.tb371fc")" -eq 4
grep -F 'vendor /vendor erofs ro wait,slotselect,logical,first_stage_mount,avb' "$out/fstab.tb371fc"
grep -F 'system /system erofs ro wait,slotselect,logical,first_stage_mount,avb=vbmeta_system' "$out/fstab.tb371fc"
cp -a "$inputs/lib/firmware/." "$out/lib/firmware"
install -m 0644 "$qs_firmware" "$out/lib/firmware/tfa98xx_QS.cnt"

add_module() {
    local path="$1"
    local filename=${path##*/}
    test ! -e "$modules/$filename"
    install -m 0644 "$path" "$modules/$filename"
    printf '%s\n' "$filename" >> "$modules/modules.load"
}

add_module "$inputs/lib/modules/rtc-pm8xxx.ko"
while IFS= read -r module; do add_module "$inputs/bin/tb371fc-wlan/$module"; done \
    < "$inputs/bin/tb371fc-wlan/modules.load"
for module in tb371fc-ktz8866.ko panel-novatek-nt36523.ko nt36523_ts.ko mm8013.ko; do
    add_module "$inputs/bin/$module"
done
for module in qcom_sysmon qcom_q6v5 qcom_glink_smem qcom_common qcom_pil_info; do
    add_module "$inputs/bin/tb371fc-adsp-probe/$module.ko"
done
while IFS= read -r module; do add_module "$inputs/bin/tb371fc-subsys/$module"; done \
    < "$inputs/bin/tb371fc-subsys/modules.load"
guarded=/var/tmp/tb371fc-sync-1207-build/fp-src/tb371fc_qseecom_compat.ko
printf '%s  %s\n' ed7f3b4a72819f73c9480b27c1d6cee67b7f20a70203a2e46614ef7a96b9a4f1 "$guarded" | sha256sum -c
install -m 0644 -T "$guarded" "$modules/tb371fc_qseecom_compat.ko"
add_module "$inputs/bin/tb371fc-adsp-probe/qcom_q6v5_pas.ko"

for module in pinctrl-lpass-lpi pinctrl-sm8250-lpass-lpi snd-soc-lpass-macro-common \
    snd-soc-lpass-rx-macro snd-soc-lpass-tx-macro soundwire-bus slimbus regmap-sdw \
    soundwire-qcom snd-soc-wcd-common snd-soc-wcd-mbhc snd-soc-wcd-classh snd-soc-wcd938x-sdw \
    snd-soc-wcd938x snd-rawmidi snd-hwdep snd-usbmidi-lib snd-usb-audio snd-soc-lpass-va-macro \
    snd-soc-qcom-sdw fuse; do
    add_module "$inputs/lib/modules/adsp/$module.ko"
done
install -m 0644 "$audio/snd-soc-tfa98xx.qs-s16.ko" "$modules/snd-soc-tfa98xx.ko"
printf 'snd-soc-tfa98xx.ko\n' >> "$modules/modules.load"
add_module "$audio/tb371fc_firstcard_listen.ko"
cat > "$modules/modules.options" <<'OPTIONS'
options snd-soc-tfa98xx fw_name=tfa98xx_QS.cnt tb371fc_probe_only=0 qs_group=1
options tb371fc_firstcard_listen qs_group=1 permit_test_pcm=1 android_media=1
OPTIONS

install -m 0644 "$kernel/modules.builtin" "$kernel/modules.builtin.modinfo" "$modules"
install -m 0644 "$modules/modules.load" "$modules/modules.order"
depmod -b "$out" -ae -F "$kernel/System.map" "$release" 2> "$work/depmod.log"
if test -s "$work/depmod.log"; then
    cat "$work/depmod.log"
    exit 1
fi
wc -l "$modules/modules.load" "$modules/modules.dep"
du -sh "$out"
sha256sum "$out/init" "$out/fstab.tb371fc" "$modules/modules.load" "$modules/modules.dep"
