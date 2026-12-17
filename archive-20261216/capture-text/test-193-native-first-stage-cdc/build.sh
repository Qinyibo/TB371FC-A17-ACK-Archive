#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
native=/mnt/d/capture/test-185-ack-ufs-data-preflight/native-boot
diag=/mnt/d/capture/test-190-ack-direct-ufs-probe
dst=/mnt/d/capture/test-193-native-first-stage-cdc
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-193-native-first-stage.XXXXXX)
cd "$work"
(cd "$native"; sha256sum -c SHA256SUMS)
(cd "$diag"; sha256sum -c SHA256SUMS)
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$native/boot.img" --out native > native.header
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$diag/test-190.img" --out old-diag > old-diag.header
mkdir native-root diag-root
(cd native-root; gzip -dc ../native/ramdisk | cpio --quiet -idm --no-absolute-filenames)
(cd diag-root; gzip -dc ../old-diag/ramdisk | cpio --quiet -idm --no-absolute-filenames init bin/busybox bin/tb371fc-reboot)
python3 -B - <<'PY'
from pathlib import Path
p = Path("diag-root/init").read_text()
start = 'bb=/bin/busybox\n'
end = 'tb371fc_cpufreq_probe() {'
assert p.count(start) == p.count(end) == 1
p = p.split(end)[0]
auto_start = p.index('(/bin/busybox sleep 130;')
auto_end = p.index('\nlog()\n', auto_start)
p = p[:auto_start] + r'''
"$bb" mkdir -p /dev /proc /sys
"$bb" mknod -m 0600 /dev/kmsg c 1 11
"$bb" mknod -m 0600 /dev/console c 5 1
"$bb" mknod -m 0666 /dev/null c 1 3
exec </dev/null >/dev/console 2>&1
''' + p[auto_end:]
old_stop = '''    while :; do
        "$bb" sleep 60
    done
'''
assert p.count(old_stop) == 1
p = p.replace(old_stop, '''    "$bb" sleep 4
    /bin/tb371fc-reboot
    "$bb" reboot -f
''')
first = p.index('if [ -x /bin/los23-diag-beacon.sh ]; then\n')
last = p.index('log "CDC ACM bound to', first)
p = p[:first] + p[last:]
p += r'''
"$bb" dmesg | "$bb" tail -n 130 > /dev/ttyGS0
log 'TB371FC_NATIVE_FIRSTSTAGE_HANDOFF installed system_a and vendor_a'
exec /bin/tb371fc-android-guard handoff
'''
Path("init").write_text(p)
PY
sh -n init
aarch64-linux-gnu-gcc -DTB371FC_RETURN_AT=115 -O2 -Wall -Wextra -Werror -static \
    -o android-guard "$repo/tools/ack-workflow/android-guard.c"
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" native/ramdisk "$gen" ramdisk.cpio.gz \
    --replace init=init --add-executable android-init=native-root/init \
    --add-executable bin/busybox=diag-root/bin/busybox \
    --add-executable bin/tb371fc-reboot=diag-root/bin/tb371fc-reboot \
    --add-executable bin/tb371fc-android-guard=android-guard
cmdline=$(sed -n 's/^command line args: //p' native.header)
test "$cmdline" = "$(cat "$repo/tools/ack-workflow/ufs-android-boot.cmdline")"
python3 -B "$mkbootimg/mkbootimg.py" \
    --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 16.0.0 --os_patch_level 2026-01 \
    --cmdline "$cmdline console=ttyGS0,115200 loglevel=7" --kernel native/kernel \
    --ramdisk ramdisk.cpio.gz --dtb native/dtb --output test-193.img
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img test-193.img --out readback > "$dst/unpack.log"
cmp native/kernel readback/kernel
cmp native/dtb readback/dtb
mkdir readback-root
(cd readback-root; gzip -dc ../readback/ramdisk | cpio --quiet -idm --no-absolute-filenames)
cmp native-root/init readback-root/android-init
cmp native-root/fstab.tb371fc readback-root/fstab.tb371fc
diff -r native-root/lib readback-root/lib
test -x readback-root/init
test "$(stat -c %s test-193.img)" -le 100663296
install -m644 test-193.img "$dst/test-193.img"
install -m644 init "$dst/init"
(cd "$dst"; sha256sum test-193.img > SHA256SUMS)
python3 -B "$repo/scripts/inspect-boot-v2.py" "$dst/test-193.img" > "$dst/inspect.json"
