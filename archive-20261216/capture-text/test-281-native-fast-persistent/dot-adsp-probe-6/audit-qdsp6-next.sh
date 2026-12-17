set -eu
o=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
src="$(readlink -f "$o/source")"
w=/mnt/d/capture/test-281-native-fast-persistent/dot-adsp-probe-6
{
grep -n -E 'compatible|MODULE_DEVICE_TABLE|APR_SVC' "$src/sound/soc/qcom/qdsp6/q6afe.c" | tail -n 10
grep -n -E 'compatible|MODULE_DEVICE_TABLE|APR_SVC' "$src/sound/soc/qcom/qdsp6/q6asm.c" | tail -n 10
grep -n -E 'compatible|MODULE_DEVICE_TABLE' "$src/sound/soc/qcom/sm8250.c" | tail -n 8
} | tee "$w/qdsp6-binding-next.txt"
