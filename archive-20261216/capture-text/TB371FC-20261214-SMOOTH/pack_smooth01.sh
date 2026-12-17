#!/usr/bin/env bash
set -euo pipefail

BIN=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213/out-vars/host/linux-x86/bin
REPO=/mnt/c/Users/<HOSTUSER>/.codex/worktrees/tb371fc-a17-batch3/TB371FC-Kernel-Evolution/aosp17/device/lenovo/tb371fc
BASE=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing86/pack86.XXdTRYjB/vendor.raw
FC=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing86/fc86.txt
WORK=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/smooth01
OUT=/mnt/d/capture/TB371FC-20261214-SMOOTH/vendor-smooth01.raw

rm -rf "$WORK"
mkdir -p "$WORK/orig" "$WORK/stage/vendor" "$WORK/check"
mount -t erofs -o loop,ro "$BASE" "$WORK/orig"
cleanup() {
    mountpoint -q "$WORK/check" && umount "$WORK/check"
    mountpoint -q "$WORK/orig" && umount "$WORK/orig"
}
trap cleanup EXIT

cp -a "$WORK/orig/." "$WORK/stage/vendor/"

# 1. Sync init.tb371fc.rc & powerhint.json (LF, 0644)
tr -d '\r' < "$REPO/rootdir/init.tb371fc.rc" > "$WORK/stage/vendor/etc/init/init.tb371fc.rc"
chmod 0644 "$WORK/stage/vendor/etc/init/init.tb371fc.rc"
tr -d '\r' < "$REPO/power/powerhint.json" > "$WORK/stage/vendor/etc/powerhint.json"
chmod 0644 "$WORK/stage/vendor/etc/powerhint.json"
python3 -m json.tool "$WORK/stage/vendor/etc/powerhint.json" > /dev/null

# 2. Append 5 native SurfaceFlinger properties to vendor/build.prop
python3 - "$WORK/stage/vendor/build.prop" <<'PY'
import sys
p = sys.argv[1]
txt = open(p, "r", encoding="utf-8").read()
props = [
    "ro.surface_flinger.max_frame_buffer_acquired_buffers=3",
    "ro.surface_flinger.use_content_detection_for_refresh_rate=true",
    "ro.surface_flinger.set_idle_timer_ms=800",
    "ro.surface_flinger.set_touch_timer_ms=200",
    "ro.surface_flinger.set_display_power_timer_ms=1000",
]
for line in props:
    k = line.split("=")[0] + "="
    assert k not in txt, f"duplicate prop {k}"
if not txt.endswith("\n"):
    txt += "\n"
txt += "\n".join(props) + "\n"
open(p, "w", encoding="utf-8", newline="\n").write(txt)
PY

# 3. Update vendor_sepolicy.cil with bl_power genfscon + composer rw_file_perms on vendor_tb_brightness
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

# 4. Gate: host_init_verifier + secilc
"$BIN/host_init_verifier" "$WORK/stage/vendor/etc/init/init.tb371fc.rc"
echo "GATE host_init_verifier: PASS"

PLAT_CIL=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213/out-vars/target/product/tb371fc/system/etc/selinux/plat_sepolicy.cil
MAP_CIL=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213/out-vars/target/product/tb371fc/system/etc/selinux/mapping/202704.cil
if [ -f "$PLAT_CIL" ] && [ -f "$MAP_CIL" ]; then
    "$BIN/secilc" -m -M true -G -N -c 30 "$PLAT_CIL" "$MAP_CIL" "$WORK/stage/vendor/etc/selinux/plat_pub_versioned.cil" "$WORK/stage/vendor/etc/selinux/vendor_sepolicy.cil" -o "$WORK/test_policy" -f /dev/null
    echo "GATE secilc: PASS"
else
    echo "GATE secilc: SKIP_MISSING_PLAT"
fi

# 5. Pack with AOSP 17 mkfs.erofs + verify
"$BIN/mkfs.erofs" -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor --file-contexts="$FC" "$WORK/vendor-smooth01.raw" "$WORK/stage/vendor" > "$WORK/mkfs.log" 2>&1
SZ=$(stat -c %s "$WORK/vendor-smooth01.raw")
test "$SZ" -le 580661248
"$BIN/fsck.erofs" "$WORK/vendor-smooth01.raw"
echo "GATE fsck.erofs: PASS ($SZ bytes)"

# 6. Remount & verify 0 unlabeled + content verification
mount -t erofs -o loop,ro "$WORK/vendor-smooth01.raw" "$WORK/check"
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
grep -c "ro.surface_flinger.max_frame_buffer_acquired_buffers=3" "$WORK/check/build.prop"
grep -c "top-app/cpus 0-7" "$WORK/check/etc/init/init.tb371fc.rc"
grep -c "490000000" "$WORK/check/etc/powerhint.json"
grep -c "bl_power" "$WORK/check/etc/selinux/vendor_sepolicy.cil"

cp -f "$WORK/vendor-smooth01.raw" "$OUT"
sha256sum "$OUT"
