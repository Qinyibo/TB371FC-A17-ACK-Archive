set -eu
o=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
w=/mnt/d/capture/test-281-native-fast-persistent/dot-adsp-probe-6
find "$o/sound/soc/qcom/qdsp6" -maxdepth 2 -type f -name '*.ko' | sort > "$w/qdsp6-built-modules.txt"
cat "$w/qdsp6-built-modules.txt"
grep -E 'CONFIG_SND_SOC_QDSP6|CONFIG_QCOM_APR' "$o/.config"
