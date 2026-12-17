set -euo pipefail
base="$VSO/vendor_sepolicy.unversioned.cil/android_common/tb371fc/vendor_sepolicy.unversioned.cil.conf"
pub="$VSO/pub_policy.cil/android_common/tb371fc/pub_policy.cil"
python3 - "$base" <<'PY'
from pathlib import Path
import sys
a=Path(sys.argv[1]).read_text()
def insert(s,n,t):
 assert s.count(n)==1
 return s.replace(n,t+'\n'+n)
a=insert(a,'#line 1 "system/sepolicy/vendor/hal_usb_gadget_default.te"',Path('hal_usb_gadget_default.te').read_text())
a=insert(a,'#line 1 "device/lenovo/tb371fc/sepolicy/vendor/genfs_contexts"',Path('genfs_contexts').read_text())
Path('candidate.conf').write_text(a)
PY
for variant in orig candidate;do
 conf="$base"
 if [ "$variant" = candidate ]; then conf=candidate.conf; fi
 "$H/checkpolicy" -C -M -c 30 -o "$variant.cil" "$conf"
 "$H/build_sepolicy" filter_out -f "$VSO/reqd_policy_mask.cil/android_common/reqd_policy_mask.cil" -t "$variant.cil"
 "$H/version_policy" -b "$pub" -n 202704 -t "$variant.cil" -o "$variant.rev"
 "$H/build_sepolicy" filter_out -f "$VSO/plat_pub_versioned.cil/android_common/tb371fc/plat_pub_versioned.cil" -t "$variant.rev"
done
diff -u <(grep -v '^;' orig.rev) <(grep -v '^;' "$VSO/vendor_sepolicy.cil/android_common/tb371fc/vendor_sepolicy.cil")
python3 - <<'PY'
from pathlib import Path
def rules(f): return [l for l in Path(f).read_text().splitlines() if not l.startswith(";")]
p=rules('orig.rev')
q=rules('candidate.rev')
d=[l for l in q if l not in set0] if (set0:=set(p)) else []
assert len(d)==5 and all(l.startswith(('(allow hal_usb_gadget_default ', '(genfscon sysfs "/devices/platform/soc@0/a6f8800.usb/')) for l in d),d[:8]
assert [l for l in q if l not in d]==p
Path('new-rules.cil').write_text('\n'.join(d)+'\n')
print(*d,sep='\n')
PY
policies=(system/etc/selinux/plat_sepolicy.cil system/etc/selinux/plat_sepolicy_genfs_202704.cil system/etc/selinux/mapping/202704.cil system_ext/etc/selinux/{system_ext_sepolicy.cil,mapping/202704.cil} product/etc/selinux/{product_sepolicy.cil,mapping/202704.cil} vendor/etc/selinux/{plat_pub_versioned.cil,vendor_sepolicy.cil})
"$H/secilc" -m -M true -G -c 30 -o stock.bin -f stock.fc "${policies[@]}"
"$H/secilc" -m -M true -G -c 30 -o candidate.bin -f candidate.fc "${policies[@]}" new-rules.cil
cmp stock.fc candidate.fc
echo POLICY_CHECK_PASS
