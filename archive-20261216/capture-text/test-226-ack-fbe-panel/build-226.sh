#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
dst=/mnt/d/capture/test-226-ack-fbe-panel
base=/mnt/d/capture/test-225-ack-fbe-user0/test-225.img
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
cpio_tool=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-panel-226.XXXXXX)
cd "$work"
printf '%s  %s\n' f22ae133dc871c07c16d7c0a98bb710fb7f77195987b0452bd712fc2e50de656 "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out base > before.header
mkdir old new
relative=bin/tb371fc-android-guard
(cd old; gzip -dc ../base/ramdisk | cpio --quiet -idm --no-absolute-filenames)
aarch64-linux-gnu-gcc -O2 -static -s -Wall -Wextra -Werror -DTB371FC_RETURN_AT=30 "$repo/tools/ack-workflow/android-guard.c" -o prev
cmp prev "old/$relative"
aarch64-linux-gnu-gcc -O2 -static -s -Wall -Wextra -Werror -DTB371FC_RETURN_AT=65 "$repo/tools/ack-workflow/android-guard.c" -o guard
python3 -B - <<'PY'
from pathlib import Path
old = Path("old/init").read_text()
anchor = "log 'TB371FC_NATIVE_FIRSTSTAGE_HANDOFF Android init with UFS read-only'"
assert old.count(anchor) == 1
probe = r'''if "$bb" timeout -s KILL 4 "$bb" insmod /bin/tb371fc-ktz8866.ko &&
    "$bb" timeout -s KILL 4 "$bb" insmod /bin/panel-novatek-nt36523.ko; then
    log 'TB371FC_NATIVE_PANEL_MODULES_LOADED'
    display_found=no
    for attempt in 1 2 3 4 5 6 7 8 9 10 11 12; do
        for connector in /sys/class/drm/card*-DSI-*/status; do
            [ -f "$connector" ] || continue
            read -r status < "$connector" || continue
            [ "$status" = connected ] || continue
            mode_file=$(dirname "$connector")/modes
            read -r mode < "$mode_file" || continue
            log "TB371FC_NATIVE_PANEL_READY connector=$connector mode=$mode"
            display_found=yes
            break
        done
        [ "$display_found" = yes ] && break
        "$bb" sleep 1
    done
    [ "$display_found" = yes ] || log 'TB371FC_NATIVE_PANEL_STATUS unavailable before Android init'
else
    log 'TB371FC_NATIVE_PANEL_MODULES_FAILED'
fi
'''
Path("init").write_text(old.replace(anchor, probe + anchor))
PY
chmod 0755 init
sh -n init
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" base/ramdisk "$cpio_tool" ramdisk.gz \
    --replace "$relative=$work/guard" --replace "init=$work/init"
before_cmdline=$(sed -n 's/^command line args: //p' before.header)
cmdline=$(printf '%s\n' "$before_cmdline" | sed 's/tb371fc_dsi_delay_ms=150000/tb371fc_dsi_delay_ms=8000/')
test "$cmdline" != "$before_cmdline"
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb base/dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-226.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-226.img --out after > "$dst/unpack.log"
cmp base/kernel after/kernel
cmp base/dtb after/dtb
cmp ramdisk.gz after/ramdisk
diff -u <(sed '/^ramdisk size:/d; s/tb371fc_dsi_delay_ms=150000/tb371fc_dsi_delay_ms=8000/' before.header) \
    <(sed '/^ramdisk size:/d' "$dst/unpack.log")
(cd new; gzip -dc ../after/ramdisk | cpio --quiet -idm --no-absolute-filenames)
cmp guard "new/$relative"
cmp init new/init
diff -qr --no-dereference --exclude=init --exclude=tb371fc-android-guard --exclude=dev old new
diff -u <(cd old; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort) \
    <(cd new; find dev -printf '%P %y %m %l\n' | LC_ALL=C sort)
diff -u <(cd old; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort) \
    <(cd new; find dev \( -type b -o -type c \) -exec stat -c '%n %t:%T' {} + | LC_ALL=C sort)
test "$(stat -c %s test-226.img)" -le 104857600
install -m0644 test-226.img "$dst"
(cd "$dst"; sha256sum test-226.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
