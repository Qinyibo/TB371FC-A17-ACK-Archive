set -euo pipefail
root=/mnt/d/capture/test-281-native-fast-persistent
out="$root/dot-runtime-smoke-4"
test "$(sha256sum "$root/test-281-native-fast-persistent.img" | cut -d' ' -f1)" = ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112
o=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
src="$(readlink -f "$o/source")"
pack=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py
work="$(mktemp -d /var/tmp/tb371fc-281-adsp-prereq.XXXXXX)"
python3 -B "$pack" --boot_img "$root/test-281-native-fast-persistent.img" --out "$work" > "$out/281-boot-header.txt"
"$src/scripts/extract-ikconfig" "$work/kernel" > "$out/281-embedded-kconfig.txt"
test -s "$out/281-embedded-kconfig.txt"
grep -E '^(CONFIG_|# CONFIG_)(IKCONFIG|REMOTEPROC|RPMSG|QCOM_Q6V5_PAS|QCOM_Q6V5_COMMON|QCOM_ADSP_PIL|QCOM_APR|SOUND|SND|SND_SOC|SND_SOC_QDSP6|SND_SOC_SM8250|SND_SOC_TFA98XX)([= ]|$)' "$out/281-embedded-kconfig.txt"
printf '\nfirmware names from pinned kernel driver:\n'
grep -A14 -B5 -E 'sm8250_adsp_resource|sm8250-adsp-pas' "$src/drivers/remoteproc/qcom_q6v5_pas.c" | head -n 55
