#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
base="$d/vendor_a_RC19h-linkfix.img"
name=vendor_a_RC19h-aidlwifi.img
test ! -e "$d/$name"
printf '%s  %s\n' 25fba0d5ea0813b6e35947583c7c49558debad3427e997836d3aea6ded5fa7b4 "$base" | sha256sum -c
work=$(mktemp -d /var/tmp/tb371fc-aidlwifi.XXXXXX)
mkdir -p "$work/orig" "$work/stage/vendor" "$work/check/vendor"
cleanup() {
    if mountpoint -q "$work/check/vendor"; then umount "$work/check/vendor"; fi
    if mountpoint -q "$work/orig"; then umount "$work/orig"; fi
}
trap cleanup EXIT
mount -o loop,ro -t erofs "$base" "$work/orig"
cp -a "$work/orig/." "$work/stage/vendor"
v="$work/stage/vendor"
legacy="$v/etc/init/hw/init.qcom.rc"
python3 - "$legacy" "$v" <<'PY'
from pathlib import Path
import re
import sys
legacy = Path(sys.argv[1])
vendor = Path(sys.argv[2])
source = legacy.read_text()
blocks = re.compile(r"(?m)^service wpa_supplicant /vendor/bin/hw/wpa_supplicant [^\n]*\n(?:(?!\S)[^\n]*\n|#[^\n]*\n)*")
match = blocks.search(source)
if match is None or "ISupplicant default" not in match.group():
    raise SystemExit("Existing legacy wpa_supplicant service definition differs")
source, removed = blocks.subn("", source)
if removed != 1:
    raise SystemExit(f"Expected exactly one legacy STA service, found {removed}")
legacy.write_text(source)
configs = sorted((vendor / "etc/init").rglob("*.rc"))
owners = [f for f in configs if re.search(r"(?m)^service wpa_supplicant ", f.read_text())]
if owners != [vendor / "etc/init/init.tb371fc.wpa_supplicant.rc"]:
    raise SystemExit(f"Unexpected wpa_supplicant service owners: {owners}")
if "interface aidl android.hardware.wifi.supplicant.ISupplicant/default" not in owners[0].read_text():
    raise SystemExit("AIDL interface directive missing")
PY
lib="$v/lib64/a17-hals/libkeystore-engine-wifi-hidl.so"
test ! -e "$lib"
install -m 0644 "$d/libkeystore-engine-wifi-hidl.a17.so" "$lib"
cat "$d/plat_file_contexts" "$v/etc/selinux/vendor_file_contexts" > "$work/contexts"
python3 -B "$d/audit-labels.py" "$v" "$work/contexts"
mkfs.erofs -zlz4hc -T 1230768000 --mount-point=/vendor "$d/$name" "$v"
test "$(stat -c %s "$d/$name")" -le 580661248
fsck.erofs "$d/$name"
mount -o loop,ro -t erofs "$d/$name" "$work/check/vendor"
cmp "$lib" "$work/check/vendor/lib64/a17-hals/libkeystore-engine-wifi-hidl.so"
cmp "$legacy" "$work/check/vendor/etc/init/hw/init.qcom.rc"
python3 -B "$d/audit-labels.py" "$work/check/vendor"
set +e
diff -u --label a/etc/init/hw/init.qcom.rc --label b/etc/init/hw/init.qcom.rc "$work/orig/etc/init/hw/init.qcom.rc" "$legacy" > "$d/remove-duplicate-supplicant.patch"
result=$?
set -e
test "$result" -eq 1
cd "$d"
stat -c '%n %s' "$name"
sha256sum "$name" > SHA256SUMS.aidlwifi
sha256sum -c SHA256SUMS.aidlwifi