#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
dst=/mnt/d/capture/test-223-ack-fbe-physical-misc-ro
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d /var/tmp/tb371fc-verify-native-misc.XXXXXX)
cd "$work"
python3 -B "$tools/unpack_bootimg.py" --boot_img /mnt/d/capture/test-190-ack-direct-ufs-probe/test-190.img --out seed > /dev/null
python3 -B "$tools/unpack_bootimg.py" --boot_img /mnt/d/capture/test-212-ack-metadata-ro/test-212.img --out old > /dev/null
python3 -B "$tools/unpack_bootimg.py" --boot_img "$dst/test-223.img" --out proof > /dev/null
fstab=/mnt/d/capture/test-185-ack-ufs-data-preflight/original.fstab.qcom
workflow="$repo/tools/ack-workflow"
python3 -B "$workflow/render-native-vendor-fstab.py" "$fstab" rendered.fstab
diff -u <(sed -E 's|^/dev/block/bootdevice/by-name/misc[[:space:]].*|/dev/block/by-name/misc /misc emmc defaults defaults|' /mnt/d/capture/test-186-ufs-recovery-audit/native-fstab.qcom) rendered.fstab
bash -n "$workflow/set-ufs-first-stage-fstab.sh"
bash "$workflow/set-ufs-first-stage-fstab.sh" seed/dtb candidate-ro
bash "$workflow/set-ufs-first-stage-fstab.sh" seed/dtb candidate-rw rendered.fstab
node=/firmware/android/fstab/misc
fdtput -c old/dtb "$node"
for prop in dev type mnt_flags fsmgr_flags; do
    value=$(fdtget -ts proof/dtb "$node" "$prop")
    fdtput -ts old/dtb "$node" "$prop" "$value"
    test "$(fdtget -ts candidate-ro/board.dtb "$node" "$prop")" = "$value"
    test "$(fdtget -ts candidate-rw/board.dtb "$node" "$prop")" = "$value"
done
diff -u <(dtc -q -s -I dtb -O dts old/dtb) <(dtc -q -s -I dtb -O dts candidate-ro/board.dtb)
grep -Fx '/dev/block/by-name/misc /misc emmc defaults defaults' candidate-ro/fstab.tb371fc candidate-rw/fstab.tb371fc rendered.fstab
test "$(fdtget -ts candidate-rw/board.dtb /firmware/android/fstab/metadata mnt_flags)" = noatime,nosuid,nodev
sed -E 's|^/dev/block/bootdevice/by-name/misc[[:space:]]|/dev/block/loop3 |' "$fstab" > unsafe.fstab
if python3 -B "$workflow/render-native-vendor-fstab.py" unsafe.fstab unsafe-output.fstab; then
    echo 'RAM misc input was wrongly accepted' >&2
    exit 1
fi
test ! -e unsafe-output.fstab
printf 'Default DT, read-write metadata variant, and vendor fstab verified; invalid misc rejected.\n'
