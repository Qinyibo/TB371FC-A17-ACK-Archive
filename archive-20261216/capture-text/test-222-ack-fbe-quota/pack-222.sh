#!/bin/bash
set -euo pipefail
if [[ $# != 2 ]]; then
    echo "usage: $0 VERIFIED_BASE_BOOT OUTPUT_DIR" >&2
    exit 2
fi
baseline=$(realpath -e -- "$1")
dst=$(realpath -e -- "$2")
build=/mnt/d/capture/test-222-ack-fbe-quota
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
mkboot=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
out=$(cat "$build/kernel-out.txt")
case "$out" in /var/tmp/tb371fc-222-fbe-quota.*) ;; *) exit 2 ;; esac
work=$(mktemp -d /var/tmp/tb371fc-pack-quota.XXXXXX)
cd "$work"
printf '%s  %s\n' 71425f141c9dfc7ad6639af26db3dfd87e5e20aba2187715550a1cfc8e77b324 "$baseline" | sha256sum -c
(cd "$build"; sha256sum -c SHA256SUMS; sha256sum -c touch.sha256)
cmp "$build/Image" "$out/arch/arm64/boot/Image"
cmp "$build/Module.symvers" "$out/Module.symvers"
cmp "$build/.config" "$out/.config"
grep -Fx CONFIG_QFMT_V2=y "$build/.config"
grep -Fx CONFIG_QUOTA_TREE=y "$build/.config"
python3 -B "$mkboot/unpack_bootimg.py" --boot_img "$baseline" --out base > base.header
mkdir old checked
(cd old; gzip -dc ../base/ramdisk | cpio --quiet -idm --no-absolute-filenames)
release=$(cat "$out/include/config/kernel.release")
args=()
: > "$dst/modules.sha256"
find "$out" -type f -name '*.ko' -print > complete-modules.txt
printf '%s\n' "$build/nt36523_ts.ko" >> complete-modules.txt
while IFS= read -r -d '' module; do
    name=$(basename "$module")
    mapfile -t matches < <(grep -F "/$name" complete-modules.txt | awk -F/ -v name="$name" '$NF == name')
    if [[ ${#matches[@]} != 1 ]]; then
        printf 'Expected one fresh module for %s, found %s\n' "$module" "${#matches[@]}" >&2
        exit 1
    fi
    new=${matches[0]}
    test "$(modinfo -F vermagic "$new" | awk '{print $1}')" = "$release"
    modprobe --show-modversions "$new" > module.versions
    awk 'NR == FNR { crc[$2] = tolower($1); next }
        tolower($1) != crc[$2] { print "CRC mismatch:", $2 > "/dev/stderr"; bad=1 }
        END { exit bad }' "$build/Module.symvers" module.versions
    installed=${module#old/}
    mkdir -p "modules/$(dirname "$installed")"
    packed="modules/$installed"
    install -m0644 "$new" "$packed"
    llvm-strip --strip-debug "$packed"
    test "$(modinfo -F vermagic "$packed")" = "$(modinfo -F vermagic "$module")"
    modprobe --show-modversions "$packed" | cmp module.versions -
    args+=(--replace "$installed=$work/$packed")
    sha256sum "$work/$packed" >> "$dst/modules.sha256"
done < <(find old -type f -name '*.ko' -print0 | sort -z)
test -s "$dst/modules.sha256"
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" base/ramdisk "$out/usr/gen_init_cpio" ramdisk.gz "${args[@]}"
cmdline=$(sed -n 's/^command line args: //p' base.header)
python3 -B "$mkboot/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel "$build/Image" --dtb base/dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-222.img
python3 -B "$mkboot/unpack_bootimg.py" --boot_img test-222.img --out readback > "$dst/unpack.log"
cmp "$build/Image" readback/kernel
cmp base/dtb readback/dtb
cmp ramdisk.gz readback/ramdisk
diff -u <(sed '/^ramdisk size:/d; /^kernel_size:/d' base.header) <(sed '/^ramdisk size:/d; /^kernel_size:/d' "$dst/unpack.log")
(cd checked; gzip -dc ../readback/ramdisk | cpio --quiet -idm --no-absolute-filenames)
while IFS= read -r -d '' file; do
    cmp "$file" "checked/${file#old/}"
done < <(find old -type f ! -name '*.ko' -print0)
for ((i=1; i<${#args[@]}; i+=2)); do
    entry=${args[i]}
    cmp "${entry#*=}" "checked/${entry%%=*}"
done
test "$(fdtget -tx readback/dtb /soc@0/pinctrl@f100000 gpio-reserved-ranges)" = '1c 4'
test "$(fdtget -tx readback/dtb /soc@0/pinctrl@f100000 wakeup-parent)" = "$(fdtget -tx base/dtb /soc@0/pinctrl@f100000 wakeup-parent)"
test "$(stat -c %s test-222.img)" -le 104857600
install -m0644 test-222.img "$dst"
(cd "$dst"; sha256sum test-222.img > boot.sha256; sha256sum -c boot.sha256; cat boot.sha256)
