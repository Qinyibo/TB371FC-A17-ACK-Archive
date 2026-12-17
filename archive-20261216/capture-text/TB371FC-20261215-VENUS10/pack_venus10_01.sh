#!/usr/bin/env bash
set -euo pipefail

BIN=/var/tmp/tb371fc-power-1212a/unified-1213/board-1213/out-vars/host/linux-x86/bin
BASE=/mnt/d/capture/TB371FC-20261214-SMOOTH/vendor-smooth05.raw
FC=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/m5-enforcing86/fc86.txt
WORK=/mnt/aosp17/tb371fc-m3-23.P5Q9BtRP/venus10_01
OUT=/mnt/d/capture/TB371FC-20261215-VENUS10/vendor-venus10-01.raw

# 1. Verify all rebuilt binaries are 64-bit AArch64 + >=16 KiB LOAD alignment
python3 - "$WORK/bins" <<'PY'
import os, subprocess, sys
root = sys.argv[1]
cnt = 0
for dp, _, fns in os.walk(root):
    for fn in fns:
        p = os.path.join(dp, fn)
        cnt += 1
        h = subprocess.check_output(["readelf", "-h", p], text=True)
        assert "AArch64" in h, f"Not AArch64: {p}"
        l = subprocess.check_output(["readelf", "-lW", p], text=True)
        for line in l.splitlines():
            parts = line.split()
            if parts and parts[0] == "LOAD":
                align = int(parts[-1], 16)
                assert align >= 0x4000, f"Alignment < 16K ({hex(align)}): {p}"
print(f"GATE all_{cnt}_elf_16k: PASS")
PY

# 2. Pack vendor-venus10-01.raw based on vendor-smooth05.raw
rm -rf "$WORK/orig" "$WORK/stage" "$WORK/check"
mkdir -p "$WORK/orig" "$WORK/stage/vendor" "$WORK/check"
mount -t erofs -o loop,ro "$BASE" "$WORK/orig"
cleanup() {
    mountpoint -q "$WORK/check" && umount "$WORK/check"
    mountpoint -q "$WORK/orig" && umount "$WORK/orig"
}
trap cleanup EXIT

cp -a "$WORK/orig/." "$WORK/stage/vendor/"
for f in $(cd "$WORK/bins" && find . -type f); do
    cp -f "$WORK/bins/$f" "$WORK/stage/vendor/$f"
    case "$f" in
        ./bin/*) chmod 0755 "$WORK/stage/vendor/$f" ;;
        *) chmod 0644 "$WORK/stage/vendor/$f" ;;
    esac
done

"$BIN/mkfs.erofs" -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor --file-contexts="$FC" "$WORK/vendor-venus10-01.raw" "$WORK/stage/vendor" > "$WORK/mkfs.log" 2>&1
SZ=$(stat -c %s "$WORK/vendor-venus10-01.raw")
test "$SZ" -le 580661248
"$BIN/fsck.erofs" "$WORK/vendor-venus10-01.raw"
echo "GATE fsck.erofs: PASS ($SZ bytes)"

mount -t erofs -o loop,ro "$WORK/vendor-venus10-01.raw" "$WORK/check"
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

cp -f "$WORK/vendor-venus10-01.raw" "$OUT"
sha256sum "$OUT"
