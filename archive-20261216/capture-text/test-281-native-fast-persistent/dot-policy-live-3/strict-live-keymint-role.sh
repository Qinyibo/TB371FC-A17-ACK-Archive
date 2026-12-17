set -eu
d=/mnt/d/capture/test-281-native-fast-persistent/dot-policy-live-3
r=/mnt/d/capture/test-258-ufs-bundle-autostart
tool="$(cat "$r/secilc-work-path")/tool/usr/bin/secilc"
w="$(mktemp -d /var/tmp/tb371fc-keymint-role.XXXXXX)"
mapfile -t files < "$r/policy-compile-inputs.txt"
test "${#files[@]}" -eq 10
python3 - "$w" "$d/live-selinux-inputs.tar" <<'PY'
from pathlib import Path
import re,sys,tarfile
w,tar=map(Path,sys.argv[1:])
with tarfile.open(tar) as t:
    system=t.extractfile('system/etc/selinux/plat_sepolicy.cil').read()
    ext=t.extractfile('system_ext/etc/selinux/system_ext_sepolicy.cil').read()
    vendor=t.extractfile('vendor/etc/selinux/vendor_sepolicy.cil').read()
assert b'(typeattribute hal_keymint)\n' in system and b'(typeattribute hal_keymint_server)\n' in system
assert re.search(rb'(?m)^\(typeattributeset halserverdomain [^\n]*\bhal_keymaster_default\b',vendor)
sel=re.compile(rb'^\((?:allow|allowx)\s+phhsu_daemon\s')
lines=ext.splitlines(keepends=True)
assert sum(bool(sel.match(l)) for l in lines)==146
(w/'system_ext.trimmed.cil').write_bytes(b''.join(l for l in lines if not sel.match(l)))
vote=b'\n(typeattributeset hal_keymint (hal_keymaster_default))\n(typeattributeset hal_keymint_server (hal_keymaster_default))\n'
assert vote.strip() not in vendor
(w/'vendor.role-only.cil').write_bytes(vendor+vote)
(w/'role-only-delta.cil').write_bytes(vote)
PY
test "${files[3]}" = "$r/policy-input/system_ext/system_ext_sepolicy.cil"
test "${files[9]}" = "$r/policy-input/vendor/vendor_sepolicy.cil"
files[3]="$w/system_ext.trimmed.cil"
files[9]="$w/vendor.role-only.cil"
cp "$w/role-only-delta.cil" "$d/offline-role-only-delta.cil"
sha256sum "${files[@]}" > "$d/strict-live-keymint-role.inputs.sha256"
cd "$w"
set +e
"$tool" -m -M true -G -c 30 -o contrast.sepolicy -f contrast.fc "${files[@]}" > "$d/strict-live-keymint-role.log" 2>&1
rc=$?
set -e
printf 'compiler_exit=%s\n' "$rc"
printf 'neverallow='; grep -c '^neverallow check failed' "$d/strict-live-keymint-role.log" || true
printf 'neverallowx='; grep -c '^neverallowx check failed' "$d/strict-live-keymint-role.log" || true
