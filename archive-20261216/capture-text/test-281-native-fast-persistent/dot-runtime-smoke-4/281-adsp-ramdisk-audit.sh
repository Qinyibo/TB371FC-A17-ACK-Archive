set -euo pipefail
root=/mnt/d/capture/test-281-native-fast-persistent
out="$root/dot-runtime-smoke-4"
pack=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py
work="$(mktemp -d /var/tmp/tb371fc-281-adsp-ramdisk.XXXXXX)"
python3 -B "$pack" --boot_img "$root/test-281-native-fast-persistent.img" --out "$work" >/dev/null
gzip -dc "$work/ramdisk" | cpio -it --quiet > "$out/281-ramdisk-filelist.txt"
printf 'ramdisk audio/DSP inputs:\n'
grep -Ei 'qcom_q6|qcom-q6|q6afe|q6dsp|qcom_apr|qcom-apr|snd[_-]|tfa98|adsp\.(mdt|mbn|b[0-9]+)' "$out/281-ramdisk-filelist.txt" > "$out/281-ramdisk-audio-list.txt" || true
cat "$out/281-ramdisk-audio-list.txt"
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
printf '\ntracked firmware candidates:\n'
git -C "$repo" ls-files | grep -Ei '(^|/)adsp\.(mdt|mbn|b[0-9]+)$' || true
