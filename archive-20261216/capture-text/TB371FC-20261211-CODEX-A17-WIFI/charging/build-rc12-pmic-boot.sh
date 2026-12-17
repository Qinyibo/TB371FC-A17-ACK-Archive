#!/usr/bin/env bash
set -euo pipefail

d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/charging
b=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin
k=/var/tmp/tb371fc-sync-1207-build
rc=/mnt/d/WSL/A17-RC11/boot_a_RC12.img
out="$d/boot_a_RC12-native-pm8150b.img"
tab=/var/tmp/tb371fc-rc12-power.zQUa4W/index-2.dtbo

test ! -e "$out"
printf '%s  %s\n' f99c4cdeb5c897f30a78e9ff73f052070f91d14a7e1b17efad24babeca0a9cdc "$rc" | sha256sum -c
work=$(mktemp -d /var/tmp/tb371fc-rc12-pm8150b.XXXXXX)
printf 'work=%s\n' "$work"
"$b/unpack_bootimg" --boot_img "$rc" --out "$work/original"
printf '%s  %s\n' 920ba455f864c21bf4646e3ba8d67021ef9bac9b3f7a98c4ddfe02819896068d "$work/original/dtb" | sha256sum -c
dtc -@ -I dts -O dtb -o "$work/pmic2.dtbo" "$d/tb371fc-rc12-pm8150b.dts"
fdtoverlay -i "$work/original/dtb" -o "$work/board.dtb" "$work/pmic2.dtbo"
fdtoverlay -i "$work/board.dtb" -o "$work/abl-simulated.dtb" "$tab"
bus=/soc@0/spmi@c440000/pmic@2
test "$(fdtget "$work/abl-simulated.dtb" "$bus/charger@1000" compatible)" = qcom,pm8150b-charger
test "$(fdtget -tx "$work/abl-simulated.dtb" "$bus/typec@1500/connector" sink-pdos)" = '401912c 2d12c 3c0fa c0dc213c'
test "$(fdtget -tx "$work/abl-simulated.dtb" "$bus/typec@1500" vdd-pdphy-supply)" = af
test "$(fdtget -tx "$work/abl-simulated.dtb" "$bus/charger@1000" reg)" = 1000

printf '%s  %s\n' 0af27539a5e3c49b7394330ed8666c9ce182eac96c35a11df3a896d0e59103dc "$k/modules/qcom_pm8150b_charger.ko" | sha256sum -c
modinfo -F vermagic "$k/modules/qcom_pm8150b_charger.ko"
mkdir "$work/root"
gzip -dc "$work/original/ramdisk" | cpio -it --quiet > "$work/ramdisk-file-list"
if grep -nE '^/|(^|/)\.\.(/|$)' "$work/ramdisk-file-list"; then
    printf 'Unsafe path in original ramdisk\n' >&2
    exit 1
fi
(
    cd "$work/root"
    gzip -dc "$work/original/ramdisk" | cpio -idm --quiet --no-absolute-filenames
)
subsys="$work/root/bin/tb371fc-subsys"
python3 - "$subsys/modules.load" <<'PY'
from pathlib import Path
import sys

config = Path(sys.argv[1])
lines = config.read_text().splitlines()
for old in ("tb371fc_pmic2_pd.ko", "tb371fc_charge_report.ko"):
    if lines.count(old) != 1:
        raise SystemExit(f"Expected one {old} entry")
    lines.remove(old)
index = lines.index("qcom_pmic_tcpm.ko")
lines.insert(index + 1, "qcom_pm8150b_charger.ko")
config.write_text("\n".join(lines) + "\n")
PY
rm "$subsys/tb371fc_pmic2_pd.ko" "$subsys/tb371fc_charge_report.ko"
install -m 0644 "$k/modules/qcom_pm8150b_charger.ko" "$subsys/qcom_pm8150b_charger.ko"
(
    cd "$work/root"
    find . -print0 | LC_ALL=C sort -z | cpio --null --quiet -o -H newc | gzip -n -9 > "$work/ramdisk"
)
cmdline=$("$b/unpack_bootimg" --boot_img "$rc" --out "$work/format" | sed -n 's/^command line args: //p')
test -n "$cmdline"
"$b/mkbootimg" --header_version 2 --kernel "$work/original/kernel" --ramdisk "$work/ramdisk" --dtb "$work/board.dtb" \
    --base 0 --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --tags_offset 0x100 --dtb_offset 0x1f00000 \
    --pagesize 4096 --os_version 11.0.0 --os_patch_level 2026-10 --cmdline "$cmdline" -o "$work/boot.img"
"$b/unpack_bootimg" --boot_img "$work/boot.img" --out "$work/check"
cmp "$work/original/kernel" "$work/check/kernel"
cmp "$work/ramdisk" "$work/check/ramdisk"
cmp "$work/board.dtb" "$work/check/dtb"
test "$(stat -c '%s' "$work/boot.img")" -le 100663296
install -m 0644 "$work/boot.img" "$out"
cd "$d"
sha256sum "$(basename "$out")" > SHA256SUMS
sha256sum -c SHA256SUMS