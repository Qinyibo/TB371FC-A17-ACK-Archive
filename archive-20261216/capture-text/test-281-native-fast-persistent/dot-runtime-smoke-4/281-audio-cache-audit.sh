set -euo pipefail
o=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
p=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification/private-blobs
out=/mnt/d/capture/test-281-native-fast-persistent/dot-runtime-smoke-4
test -d "$o"
find "$o" -type f \( -name 'qcom_q6v5*.ko' -o -name 'qcom-q6v5*.ko' -o -name 'apr.ko' -o -name 'snd-soc-q6*.ko' -o -name 'snd-soc-sm8250.ko' -o -name 'snd-soc-tfa98xx.ko' \) -print > "$out/281-audio-compatible-module-cache.txt"
cat "$out/281-audio-compatible-module-cache.txt"
test -e "$p/SHA256SUMS.txt"
awk '/  (\.\/)?firmware\/qcom\/sm8250\/adsp\.(mdt|b[0-9]+)$/{print}' "$p/SHA256SUMS.txt" > "$out/adsp-vendor-files.sha256"
printf 'ADSP manifest entries: '; wc -l < "$out/adsp-vendor-files.sha256"
test "$(wc -l < "$out/adsp-vendor-files.sha256")" -eq 20
(cd "$p" && sha256sum -c "$out/adsp-vendor-files.sha256") > "$out/adsp-firmware-verification.txt"
tail -3 "$out/adsp-firmware-verification.txt"
