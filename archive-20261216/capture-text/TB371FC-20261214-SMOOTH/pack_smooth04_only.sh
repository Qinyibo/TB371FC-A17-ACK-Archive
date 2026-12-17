#!/usr/bin/env bash
set -euo pipefail

BIN=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213/out-vars/host/linux-x86/bin
DEV=/mnt/c/Users/<HOSTUSER>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution/aosp17/device/lenovo/tb371fc
BASE=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing86/pack86.XXdTRYjB/vendor.raw
FC=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing86/fc86.txt
WORK=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/smooth04
OUT=/mnt/d/capture/TB371FC-20261214-SMOOTH/vendor-smooth05.raw

rm -rf "$WORK/orig" "$WORK/stage" "$WORK/check"
mkdir -p "$WORK/orig" "$WORK/stage/vendor" "$WORK/check"
mount -t erofs -o loop,ro "$BASE" "$WORK/orig"
cleanup() {
    mountpoint -q "$WORK/check" && umount "$WORK/check"
    mountpoint -q "$WORK/orig" && umount "$WORK/orig"
}
trap cleanup EXIT

cp -a "$WORK/orig/." "$WORK/stage/vendor/"
cp -f "$WORK/hwc3-service.drm" "$WORK/stage/vendor/bin/hw/android.hardware.composer.hwc3-service.drm"
chmod 0755 "$WORK/stage/vendor/bin/hw/android.hardware.composer.hwc3-service.drm"
if [ -f "$WORK/ovl_upper/target/product/tb371fc/vendor/lib64/drm_hwcomposer_atom_reporter.so" ] && [ -f "$WORK/stage/vendor/lib64/drm_hwcomposer_atom_reporter.so" ]; then
    cp -f "$WORK/ovl_upper/target/product/tb371fc/vendor/lib64/drm_hwcomposer_atom_reporter.so" "$WORK/stage/vendor/lib64/drm_hwcomposer_atom_reporter.so"
    chmod 0644 "$WORK/stage/vendor/lib64/drm_hwcomposer_atom_reporter.so"
fi

tr -d '\r' < "$DEV/rootdir/init.tb371fc.rc" > "$WORK/stage/vendor/etc/init/init.tb371fc.rc"
chmod 0644 "$WORK/stage/vendor/etc/init/init.tb371fc.rc"
tr -d '\r' < "$DEV/power/powerhint.json" > "$WORK/stage/vendor/etc/powerhint.json"
chmod 0644 "$WORK/stage/vendor/etc/powerhint.json"
python3 -m json.tool "$WORK/stage/vendor/etc/powerhint.json" > /dev/null

# Keep clean vendor/build.prop without regressive SF content-detection timers.

python3 - "$WORK/stage/vendor/etc/selinux/vendor_sepolicy.cil" <<'PY'
import sys
p = sys.argv[1]
txt = open(p, "r", encoding="utf-8").read()
gline = '(genfscon sysfs "/devices/platform/soc@0/9c0000.geniqup/994000.i2c/i2c-5/5-0011/backlight/panel0-backlight/bl_power" (u object_r vendor_tb_brightness ((s0) (s0))))'
aline = '(allow hal_graphics_composer_default vendor_tb_brightness (file (ioctl read write getattr lock append map open watch watch_reads)))'
if gline not in txt:
    txt = txt + ("\n" if not txt.endswith("\n") else "") + gline + "\n"
if aline not in txt:
    txt = txt + aline + "\n"
open(p, "w", encoding="utf-8", newline="\n").write(txt)
PY

"$BIN/host_init_verifier" "$WORK/stage/vendor/etc/init/init.tb371fc.rc"
echo "GATE host_init_verifier: PASS"

"$BIN/secilc" -m -M true -G -N -c 30 \
    /mnt/d/capture/TB371FC-20261214-SMOOTH/plat_sepolicy.cil \
    /mnt/d/capture/TB371FC-20261214-SMOOTH/202704.cil \
    "$WORK/stage/vendor/etc/selinux/plat_pub_versioned.cil" \
    "$WORK/stage/vendor/etc/selinux/vendor_sepolicy.cil" \
    -o "$WORK/test_policy" -f /dev/null
rm -f "$WORK/test_policy"
echo "GATE secilc REAL: PASS"

"$BIN/mkfs.erofs" -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor --file-contexts="$FC" "$WORK/vendor-smooth04.raw" "$WORK/stage/vendor" > "$WORK/mkfs.log" 2>&1
SZ=$(stat -c %s "$WORK/vendor-smooth04.raw")
test "$SZ" -le 580661248
"$BIN/fsck.erofs" "$WORK/vendor-smooth04.raw"
echo "GATE fsck.erofs: PASS ($SZ bytes)"

mount -t erofs -o loop,ro "$WORK/vendor-smooth04.raw" "$WORK/check"
UNLAB=$(python3 - "$WORK/check" <<'PY'
import os, sys
root = sys.argv[1]
bad = 0
for dp, dns, fns in os.walk(root):
    for p in [dp] + [os.path.join(dp, f) for f in fns]:
        ctx = os.getxattr(p, "security.selinux", follow_symlinks=False).decode("utf-8", "replace").rstrip("\x00")
        if "unlabeled" in ctx or not ctx:
            bad += 1
print(bad)
PY
)
echo "GATE unlabeled_count: $UNLAB"
test "$UNLAB" -eq 0
cmp -s "$WORK/hwc3-service.drm" "$WORK/check/bin/hw/android.hardware.composer.hwc3-service.drm"
echo "GATE hwc3_packed_exact: PASS"

cp -f "$WORK/vendor-smooth04.raw" "$OUT"
sha256sum "$OUT" "$WORK/hwc3-service.drm"
