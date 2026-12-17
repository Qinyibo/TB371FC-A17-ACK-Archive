#!/bin/bash
set -euo pipefail
out=/mnt/d/capture/test-232-vendor-ram-overlay
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
img=/mnt/d/capture/test-230-ack-load-gauge/test-230.img
k=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
printf '%s  %s\n' e4474df899bb22bc531264c916fdeb0f5c5e9c493e386f1f84df83a6fc9e4dec "$img" | sha256sum -c
(cd "$out"; sha256sum -c SHA256SUMS)
python3 -B "$mk/unpack_bootimg.py" --boot_img "$img" --out base > before.header
cmp base/kernel "$k/arch/arm64/boot/Image"
ko="$k/fs/overlayfs/overlay.ko"
test "$(modinfo -F vermagic "$ko" | cut -d ' ' -f 1)" = "$(cat "$k/include/config/kernel.release")"
test -z "$(modinfo -F depends "$ko")"
modprobe --show-modversions "$ko" > overlay.versions
test -s overlay.versions
awk 'NR == FNR {crc[$2]=tolower($1); next}
    tolower($1) != crc[$2] {print "Module CRC mismatch:", $2; bad=1}
    END {exit bad}' "$k/Module.symvers" overlay.versions

cp base/dtb board.dtb
fstab=/firmware/android/fstab
entry="$fstab/tb371fc_vendor_overlay"
fdtput -c board.dtb "$entry"
fdtput -ts board.dtb "$entry" dev tb371fc-vendor-ram
fdtput -ts board.dtb "$entry" mnt_point /vendor
fdtput -ts board.dtb "$entry" type overlay
fdtput -ts board.dtb "$entry" mnt_flags ro,lowerdir=/postinstall:/vendor
fdtput -ts board.dtb "$entry" fsmgr_flags first_stage_mount
fdtput -ts board.dtb "$entry" status okay
cp board.dtb reverted.dtb
fdtput -r reverted.dtb "$entry"
diff -u <(dtc -q -s -I dtb -O dts base/dtb) <(dtc -q -s -I dtb -O dts reverted.dtb)

gzip -dc base/ramdisk | cpio --quiet -i --to-stdout init > before.init
python3 -B - <<'PY'
from pathlib import Path

anchor = "/bin/tb371fc-android-guard prepare > /dev/kmsg 2>&1 || stop 'test storage is not read-only'\n"
addition = '''overlay_loop=/sys/class/block/loop5
[ ! -e "$overlay_loop/loop/backing_file" ] || abort_transfer 'vendor overlay loop already in use'
IFS=: read -r overlay_major overlay_minor < "$overlay_loop/dev" || abort_transfer 'vendor overlay loop missing'
[ "$overlay_major" = 7 ] || abort_transfer 'vendor overlay loop identity mismatch'
"$bb" mknod -m 0600 /dev/tb371fc-vendor-loop b "$overlay_major" "$overlay_minor" || abort_transfer 'vendor overlay mknod failed'
"$bb" losetup -r /dev/tb371fc-vendor-loop /bin/vendor-overlay.erofs || abort_transfer 'vendor overlay loop setup failed'
read -r overlay_ro < "$overlay_loop/ro" || abort_transfer 'vendor overlay cannot confirm read-only state'
[ "$overlay_ro" = 1 ] || abort_transfer 'vendor overlay loop is writable'
"$bb" mkdir -p /postinstall || abort_transfer 'vendor overlay mountpoint failed'
"$bb" mount -t erofs -o ro,nosuid,nodev,noexec /dev/tb371fc-vendor-loop /postinstall || abort_transfer 'vendor overlay staging mount failed'
"$bb" timeout -s KILL 4 "$bb" insmod /bin/overlay.ko || abort_transfer 'overlayfs module load failed'
log 'TB371FC_NATIVE_VENDOR_RAM_LAYER_MOUNTED'
'''
before = Path("before.init").read_text()
if before.count(anchor) != 1 or "/dev/tb371fc-vendor-loop" in before:
    raise SystemExit("Unexpected 230 init checkpoint")
Path("init").write_text(before.replace(anchor, anchor + addition, 1))
PY
sh -n init
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" base/ramdisk "$k/usr/gen_init_cpio" ramdisk.gz \
    --replace "init=$work/init" --replace "bin/overlay.ko=$ko" --replace "bin/vendor-overlay.erofs=$out/vendor-overlay.erofs"
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb board.dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-232.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-232.img --out after > after.header
diff -u <(sed '/^ramdisk size:/d; /^dtb size:/d' before.header) <(sed '/^ramdisk size:/d; /^dtb size:/d' after.header)
cmp base/kernel after/kernel
cmp board.dtb after/dtb
cmp ramdisk.gz after/ramdisk
mkdir old new
(cd old; gzip -dc ../base/ramdisk | cpio --quiet -idm --no-absolute-filenames)
(cd new; gzip -dc ../after/ramdisk | cpio --quiet -idm --no-absolute-filenames)
cmp "$ko" new/bin/overlay.ko
cmp "$out/vendor-overlay.erofs" new/bin/vendor-overlay.erofs
cmp init new/init
diff -qr --no-dereference --exclude=init --exclude=dev --exclude=overlay.ko --exclude=vendor-overlay.erofs old new
diff -u <(cd old; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort) \
    <(cd new; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort)
diff -u <(cd old; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) \
    <(cd new; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort)
test "$(stat -c %s test-232.img)" -le 104857600
install -m0644 test-232.img overlay.versions after.header "$out/"
diff -u before.init init > "$out/init.diff" || test "$?" -eq 1
(cd "$out"; sha256sum test-232.img > boot.sha256; sha256sum -c boot.sha256; cat boot.sha256)
