set -eu
out=/mnt/d/capture/test-281-native-fast-persistent/dot-repeat-2
ref=/mnt/d/capture/test-258-ufs-bundle-autostart
tool="$(cat "$ref/secilc-work-path")/tool/usr/bin/secilc"
test -x "$tool"
mapfile -t files < "$ref/policy-compile-inputs.txt"
test "${#files[@]}" -eq 10
for file in "${files[@]}"; do
  case "$file" in "$ref"/policy-input/*) test -f "$file";; *) exit 12;; esac
done
w="$(mktemp -d /var/tmp/tb371fc-281-strict.XXXXXX)"
cd "$w"
sha256sum "${files[@]}" > "$out/strict258-replay.inputs.sha256"
set +e
"$tool" -m -M true -G -c 30 -o baseline.sepolicy -f baseline.fc "${files[@]}" > "$out/strict258-replay.log" 2>&1
rc=$?
set -e
printf 'compiler_exit=%s\n' "$rc"
printf 'neverallow='; grep -c '^neverallow check failed' "$out/strict258-replay.log" || true
printf 'neverallowx='; grep -c '^neverallowx check failed' "$out/strict258-replay.log" || true
printf 'failure_blocks_naming_phhsu_daemon='
awk '/^neverallow(x)? check failed/ {if(hit) n++; hit=0} /phhsu_daemon/ {hit=1} END {if(hit) n++; print n+0}' "$out/strict258-replay.log"
