#!/usr/bin/env bash
set -euo pipefail
d=/mnt/d/capture/test-240-ack-entry-time-marker
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
old_out=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
export PATH="/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH"
for n in 0 4; do
    p="$d/seconds-$n"
    llvm-objcopy --dump-section ".idmap.text=$p/idmap.bin" "$p/head.o" "$p/head.copied.o"
    llvm-readelf -s "$p/head.o" | grep -E '[[:space:]]primary_entry$'
done
cmp "$d/seconds-0/.config" "$old_out/.config"
diff -u <(LC_ALL=C sort "$d/seconds-0/Module.symvers") <(LC_ALL=C sort "$old_out/Module.symvers")

python3 -B - "$d" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1])
a = (root / "seconds-0/idmap.bin").read_bytes()
b = (root / "seconds-4/idmap.bin").read_bytes()
if len(a) != len(b):
    raise SystemExit("entry object section sizes differ")
changed_words = [i for i in range(0, len(a), 4) if a[i:i+4] != b[i:i+4]]
if len(changed_words) != 1 or changed_words[0] >= 128:
    raise SystemExit(f"instruction delta does not match test design: {changed_words}")
(delta,) = changed_words
source = root / "seconds-0"
symbols = {}
for line in (source / "System.map").read_text().splitlines():
    fields = line.split()
    if len(fields) == 3 and fields[2] in {"_text", "primary_entry"}:
        symbols[fields[2]] = int(fields[0], 16)
i = symbols["primary_entry"] - symbols["_text"] + delta
image = bytearray((source / "Image").read_bytes())
if not 64 <= i <= len(image) - 4 or image[i:i+4] != a[delta:delta+4]:
    raise SystemExit("unverified file offset for replacement instruction")
print(f"primary_entry+0x{delta:x} Image+0x{i:x}: {a[delta:delta+4].hex()} -> {b[delta:delta+4].hex()}")
image[i:i+4] = b[delta:delta+4]
with (root / "seconds-4/Image").open("xb") as output:
    output.write(image)
PY

w="$(mktemp -d /var/tmp/tb371fc-240-pack.XXXXXX)"
cd "$w"
rec=/mnt/d/capture/test-238-xbl-log-control/test-238.img
normal=/mnt/d/capture/test-236-gzip-loader-control/test-236.img
printf '%s  %s\n' bf91d308adffe932ec0437c9cca9cc2be5aeba52c038bbb91b7e09d861f1f5d1 "$rec" \
    320f5e46b0f304b4b4b71d3587bbdfdb66dec9243d5bde91e240c4c832379cbf "$normal" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$rec" --out recovery > recovery.header
python3 -B "$mk/unpack_bootimg.py" --boot_img "$normal" --out normal > normal.header
cmp recovery/kernel <(gzip -dc normal/kernel)
for n in 0 4; do
    for lane in recovery normal; do
        name="test-240-${lane}-${n}"
        kernel="$d/seconds-$n/Image"
        if [[ $lane == normal ]]; then
            gzip -n -6 -c "$kernel" > "${name}.gz"
            kernel="$w/${name}.gz"
        fi
        cmdline="$(sed -n 's/^command line args: //p' "$lane.header")"
        python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
            --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
            --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
            --kernel "$kernel" --dtb "$lane/dtb" --ramdisk "$lane/ramdisk" --cmdline "$cmdline" --output "$name.img"
        python3 -B "$mk/unpack_bootimg.py" --boot_img "$name.img" --out "$name" > "$name.header"
        diff -u <(sed '/^kernel_size:/d' "$lane.header") <(sed '/^kernel_size:/d' "$name.header")
        cmp "$lane/dtb" "$name/dtb"
        cmp "$lane/ramdisk" "$name/ramdisk"
        cmp "$kernel" "$name/kernel"
        test "$(stat -c %s "$name.img")" -le 100663296
        if [[ $lane == normal ]]; then
            gzip -dc "$name/kernel" | cmp "$d/seconds-$n/Image" -
            truncate -s 100663296 "$name.img"
        fi
        install -m0644 "$name.img" "$name.header" "$d/"
    done
done
cd "$d"
sha256sum test-240-*.img > SHA256SUMS
sha256sum -c SHA256SUMS
