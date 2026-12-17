#!/bin/bash
set -euo pipefail

dst=/mnt/d/capture/test-211-dtb-metadata-byname
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification

cd "$dst"

# ---------------------------------------------------------------- SHA256SUMS
{
    echo "# test-211 family: three single-variable variants of the ACK boot image"
    echo "# base = /mnt/d/capture/test-206-direct-ack-vbmeta-uevents/test-206.img"
    echo "#   fd1c7b398635f598555118f8897344be90b4106daeded12da36b23d04f71b08e  test-206.img  (reference)"
    echo "#"
    echo "# A) test-211.img  : DT  /firmware/android/fstab/metadata/dev"
    echo "#                    = /dev/block/by-name/metadata   (208 used the wrong /dev/block/sda11)"
    echo "# B) test-211m.img : test-211 + the ACK211 early boot marker in the initramfs /init"
    echo "# C) test-211e.img : test-211 + 'earlycon=msm_geni_serial,0xa90000' prepended to the cmdline"
    echo ""
    sha256sum test-211.img test-211m.img test-211e.img
} > SHA256SUMS
sha256sum -c <(grep -E '^[0-9a-f]{64}  ' SHA256SUMS)

# ---------------------------------------------------------------- inspect.json
python3 -B "$repo/scripts/inspect-boot-v2.py" test-211.img  > inspect-test-211.json
python3 -B "$repo/scripts/inspect-boot-v2.py" test-211m.img > inspect-test-211m.json
python3 -B "$repo/scripts/inspect-boot-v2.py" test-211e.img > inspect-test-211e.json
python3 -B "$repo/scripts/inspect-boot-v2.py" \
    test-211.img test-211m.img test-211e.img > inspect.json

echo
echo "=== inspect.json (all three) ==="
cat inspect.json
