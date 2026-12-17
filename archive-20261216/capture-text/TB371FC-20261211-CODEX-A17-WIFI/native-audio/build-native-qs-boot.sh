#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/native-audio
boot=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI/charging/boot_a_RC12-native-pm8150b.img
b=/mnt/aosp17/aosp17-qpr2-work/out/host/linux-x86/bin
out=boot_a_RC12-native-qs-capture.img
test ! -e "$d/$out"
printf '%s  %s\n' 395a632504036b33b84c51045b99ddfa75b4bd83f3b05b7777dedeafb04dc3da "$boot" | sha256sum -c
(cd "$d"; sha256sum -c SHA256SUMS)
w=$(mktemp -d /var/tmp/tb371fc-a17-qs-boot.XXXXXX)
printf 'work=%s\n' "$w"
"$b/unpack_bootimg" --boot_img "$boot" --out "$w/orig" | tee "$w/cmdline"
mkdir "$w/root"
gzip -dc "$w/orig/ramdisk" | cpio -it --quiet > "$w/files"
if grep -nE '^/|(^|/)\.\.(/|$)' "$w/files"; then
    echo 'Unsafe path in source ramdisk' >&2
    exit 1
fi
(cd "$w/root"; gzip -dc "$w/orig/ramdisk" | cpio -idm --quiet --no-absolute-filenames)
sub="$w/root/bin/tb371fc-subsys"
test ! -e "$sub/snd-soc-qcom-sdw.ko"
install -m 0644 "$d/snd-soc-qcom-sdw.ko" "$sub/"
python3 - "$sub/modules.load" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
items = p.read_text().splitlines()
if "snd-soc-qcom-sdw.ko" in items or items.count("q6asm-dai.ko") != 1:
    raise SystemExit("Unexpected RC12 module order")
# The helper itself exports symbols but has no soundwire module imports.
items.insert(items.index("q6asm-dai.ko") + 1, "snd-soc-qcom-sdw.ko")
p.write_text("\n".join(items) + "\n")
PY
(cd "$w/root"; find . -print0 | LC_ALL=C sort -z | cpio --null --quiet -o -H newc | gzip -n -9 > "$w/ramdisk")
args=$(sed -n 's/^command line args: //p' "$w/cmdline")
test -n "$args"
"$b/mkbootimg" --header_version 2 --kernel "$w/orig/kernel" --ramdisk "$w/ramdisk" --dtb "$d/board.dtb" \
    --base 0 --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --tags_offset 0x100 --dtb_offset 0x1f00000 \
    --pagesize 4096 --os_version 11.0.0 --os_patch_level 2026-10 --cmdline "$args" -o "$w/boot.img"
"$b/unpack_bootimg" --boot_img "$w/boot.img" --out "$w/check"
cmp "$w/orig/kernel" "$w/check/kernel"
cmp "$d/board.dtb" "$w/check/dtb"
cmp "$w/ramdisk" "$w/check/ramdisk"
test "$(stat -c '%s' "$w/boot.img")" -le 100663296
install -m 0644 "$w/boot.img" "$d/$out"
cd "$d"
sha256sum "$out" > BOOT.SHA256
sha256sum -c BOOT.SHA256
