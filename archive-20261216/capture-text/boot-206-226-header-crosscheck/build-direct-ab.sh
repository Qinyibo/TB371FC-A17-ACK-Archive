#!/bin/bash
set -euo pipefail
root=/mnt/d/capture/boot-206-226-header-crosscheck
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
first=/mnt/d/capture/test-206-direct-ack-vbmeta-uevents/test-206.img
second=/mnt/d/capture/test-222-ack-fbe-quota/test-222.img
work=$(mktemp -d /var/tmp/tb371fc-direct-ab.XXXXXX)
cd "$work"
(cd "$(dirname "$first")"; sha256sum -c SHA256SUMS)
(cd "$(dirname "$second")"; sha256sum -c boot.sha256)
python3 -B "$mk/unpack_bootimg.py" --boot_img "$first" --out good > good.header
python3 -B "$mk/unpack_bootimg.py" --boot_img "$second" --out newer >/dev/null
test "$(stat -c %s good/kernel)" -eq "$(stat -c %s newer/kernel)"
mkdir old
(cd old; gzip -dc ../good/ramdisk | cpio --quiet -idm --no-absolute-filenames init)
python3 -B - <<'PY'
from pathlib import Path
old = Path("old/init").read_text()
cut = "printf 'TB371FC_PSTORE_BEGIN"
assert old.count(cut) == 1
control = old.split(cut)[0]
control = control.replace("sleep 130;", "sleep 45;", 1)
start = 'if [ -x /bin/los23-diag-beacon.sh ]; then\n'
end = 'log "CDC ACM bound to'
assert control.count(start) == 1 and control.count(end) == 1
control = control[:control.index(start)] + control[control.index(end):]
control += r'''
read -r uptime ignored < /proc/uptime
printf 'TB371FC_DIRECT_BOOT_CONTROL kernel=%s uptime=%s\n' "$("$bb" uname -r)" "$uptime" >/dev/ttyGS0
"$bb" sleep 2
printf 'TB371FC_DIRECT_BOOT_CONTROL_RETURN\n' >/dev/ttyGS0
/bin/tb371fc-reboot
stop 'direct-boot control reboot returned unexpectedly'
'''
Path("init").write_text(control)
PY
chmod 0755 init
sh -n init
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" good/ramdisk "$gen" probe.gz --replace "init=$work/init"
cmdline=$(sed -n 's/^command line args: //p' good.header)
for flavor in good newer; do
    output="boot-a-check-$flavor.img"
    python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
        --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
        --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
        --kernel "$flavor/kernel" --dtb good/dtb --ramdisk probe.gz --cmdline "$cmdline" --output "$output"
    truncate -s 100663296 "$output"
    python3 -B "$mk/unpack_bootimg.py" --boot_img "$output" --out "readback-$flavor" > "$root/$output.header"
    cmp "$flavor/kernel" "readback-$flavor/kernel"
    cmp good/dtb "readback-$flavor/dtb"
    cmp probe.gz "readback-$flavor/ramdisk"
    test "$(stat -c %s "$output")" = 100663296
    install -m0644 "$output" "$root/"
done
diff -u "$root/boot-a-check-good.img.header" "$root/boot-a-check-newer.img.header"
(cd "$root"; sha256sum boot-a-check-good.img boot-a-check-newer.img > direct-ab.sha256; sha256sum -c direct-ab.sha256)
