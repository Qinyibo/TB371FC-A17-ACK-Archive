#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
out=$(mktemp -d /var/tmp/tb371fc-fstab-verify.XXXXXX)
tool="$repo/tools/ack-workflow/set-ufs-first-stage-fstab.sh"
bootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg/unpack_bootimg.py
vendor=/mnt/d/capture/test-186-ufs-recovery-audit/native-fstab.qcom
python3 -B "$bootimg" --boot_img /mnt/d/capture/test-190-ack-direct-ufs-probe/test-190.img --out "$out/seed" > /dev/null
python3 -B "$bootimg" --boot_img /mnt/d/capture/test-212-ack-metadata-ro/test-212.img --out "$out/212" > /dev/null
bash -n "$tool"
bash "$tool" "$out/seed/dtb" "$out/ro"
bash "$tool" "$out/seed/dtb" "$out/rw" "$vendor"
fdt_path=/firmware/android/fstab/metadata
test "$(fdtget -ts "$out/ro/board.dtb" "$fdt_path" mnt_flags)" = ro,noload,noatime,nosuid,nodev
test "$(fdtget -ts "$out/rw/board.dtb" "$fdt_path" mnt_flags)" = noatime,nosuid,nodev
for mode in ro rw; do
    dtb="$out/$mode/board.dtb"
    test "$(fdtget -ts "$dtb" "$fdt_path" dev)" = /dev/block/by-name/metadata
    test "$(fdtget -ts "$dtb" /firmware/android/vbmeta parts)" = vbmeta,vbmeta_system,boot
    test "$(fdtget -tx "$dtb" /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
    test "$(fdtget -tx "$dtb" /soc@0/pinctrl@f100000 wakeup-parent)" = "$(fdtget -tx "$out/seed/dtb" /soc@0/pinctrl@f100000 wakeup-parent)"
    test "$(awk '$2 == "/metadata" { c++ } END { print c }' "$out/$mode/fstab.tb371fc")" = 1
done
diff -u <(dtc -q -s -I dtb -O dts "$out/212/dtb") <(dtc -q -s -I dtb -O dts "$out/ro/board.dtb")
sed 's|^/dev/block/by-name/metadata |/dev/block/sda11 |' "$vendor" > "$out/bad"
if bash "$tool" "$out/seed/dtb" "$out/invalid" "$out/bad"; then
    echo 'Unsafe vendor row was accepted' >&2
    exit 1
fi
test ! -e "$out/invalid"
printf 'Both fstab modes and GPIO/PDC verified. Default DT content matches real test 212. Invalid metadata path rejected.\n'
