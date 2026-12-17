set -eu
out=/mnt/d/capture/test-281-native-fast-persistent/dot-repeat-2
ref=/mnt/d/capture/test-258-ufs-bundle-autostart
tool="$(cat "$ref/secilc-work-path")/tool/usr/bin/secilc"
test -x "$tool"
mapfile -t files < "$ref/policy-compile-inputs.txt"
test "${#files[@]}" -eq 10
w="$(mktemp -d /var/tmp/tb371fc-281-phhsu.XXXXXX)"
cd "$w"
source="$ref/policy-input/system_ext/system_ext_sepolicy.cil"
test "${files[3]}" = "$source"
python3 - "$source" "$w/system_ext.without-direct-phhsu-allows.cil" "$out/strict258-minus-direct-phhsu.removed.txt" <<'PY'
import pathlib, re, sys
src, dst, diff = map(pathlib.Path, sys.argv[1:])
lines = src.read_bytes().splitlines(keepends=True)
pattern = re.compile(rb'^\((?:allow|allowx)\s+phhsu_daemon\s')
removed = [line for line in lines if pattern.match(line)]
assert removed and all(line.count(b'(') == line.count(b')') for line in removed)
dst.write_bytes(b''.join(line for line in lines if not pattern.match(line)))
diff.write_bytes(b''.join(removed))
print(f'only_direct_phhsu_allow_rules_removed={len(removed)}', flush=True)
PY
files[3]="$w/system_ext.without-direct-phhsu-allows.cil"
sha256sum "${files[@]}" > "$out/strict258-minus-direct-phhsu.inputs.sha256"
set +e
"$tool" -m -M true -G -c 30 -o contrast.sepolicy -f contrast.fc "${files[@]}" > "$out/strict258-minus-direct-phhsu.log" 2>&1
rc=$?
set -e
printf 'compiler_exit=%s\n' "$rc"
printf 'neverallow='; grep -c '^neverallow check failed' "$out/strict258-minus-direct-phhsu.log" || true
printf 'neverallowx='; grep -c '^neverallowx check failed' "$out/strict258-minus-direct-phhsu.log" || true
