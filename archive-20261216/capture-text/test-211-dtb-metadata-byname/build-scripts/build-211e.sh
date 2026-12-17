#!/bin/bash
# Build test-211e.img : test-211.img with exactly one variable changed ->
# the kernel command line.  The parameter "earlycon=msm_geni_serial,0xa90000"
# (the stock boot_a parameter) is prepended; every other cmdline parameter,
# the kernel, the ramdisk and the device tree stay byte-for-byte identical
# to test-211.img.
set -euo pipefail

dst=/mnt/d/capture/test-211-dtb-metadata-byname
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
here=/mnt/c/Users/<HOSTUSER>/.minimax/sessions/mvs_5702876420c34bcab75e7c410a386764/workspace
work=/var/tmp/tb371fc-211e-build

rm -rf "$work"; mkdir -p "$work"; cd "$work"

python3 -B "$tools/unpack_bootimg.py" --boot_img "$dst/test-211.img" --out base > base.header
cmdline211=$(sed -n 's/^command line args: //p' base.header)
test -n "$cmdline211"
test -z "$(sed -n 's/^additional command line args: //p' base.header)"

prefix='earlycon=msm_geni_serial,0xa90000 '
cmdline="${prefix}${cmdline211}"
printf '%s' "$cmdline" > expected-cmdline-211e.txt
printf 'cmdline length: %d (211: %d, delta: +%d)\n' \
    "${#cmdline}" "${#cmdline211}" "$(( ${#cmdline} - ${#cmdline211} ))"

python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb base/dtb --ramdisk base/ramdisk \
    --cmdline "$cmdline" --output test-211e.img

python3 -B "$tools/unpack_bootimg.py" --boot_img test-211e.img --out readback > readback.header

# kernel / ramdisk / dtb must be byte-identical to test-211
cmp base/kernel  readback/kernel
cmp base/ramdisk readback/ramdisk
cmp base/dtb     readback/dtb

# header comparison: only the two cmdline fields may differ
python3 - <<'PY' > header-diff-211-vs-211e.txt
import struct

def fields(path):
    hdr = open(path, 'rb').read(1660)
    return {
        'header_version': struct.unpack_from('<I', hdr, 40)[0],
        'kernel_size': struct.unpack_from('<I', hdr, 8)[0],
        'ramdisk_size': struct.unpack_from('<I', hdr, 16)[0],
        'second_size': struct.unpack_from('<I', hdr, 24)[0],
        'page_size': struct.unpack_from('<I', hdr, 36)[0],
        'os_version': struct.unpack_from('<I', hdr, 44)[0],
        'name': hdr[48:64],
        'cmdline': hdr[0x40:0x40+512].split(b'\x00')[0].decode(),
        'image_id': hdr[0x240:0x260].hex(),
        'extra_cmdline': hdr[0x260:0x260+1024].split(b'\x00')[0].decode(),
        'recovery_dtbo_size': struct.unpack_from('<I', hdr, 1632)[0],
        'recovery_dtbo_offset': struct.unpack_from('<Q', hdr, 1636)[0],
        'header_size': struct.unpack_from('<I', hdr, 1644)[0],
        'dtb_size': struct.unpack_from('<I', hdr, 1648)[0],
    }

a = fields('/mnt/d/capture/test-211-dtb-metadata-byname/test-211.img')
b = fields('/var/tmp/tb371fc-211e-build/test-211e.img')
print('field                     test-211                          test-211e')
for key in a:
    same = 'SAME' if a[key] == b[key] else 'DIFF'
    print(f'{key:24s} {str(a[key])[:36]:36s} {str(b[key])[:36]:36s} {same}')
PY

# the two cmdline fields must reconstruct the intended command line exactly
python3 - <<'PY'
import struct
hdr = open('/var/tmp/tb371fc-211e-build/test-211e.img', 'rb').read(1660)
cmd = hdr[0x40:0x40+512].split(b'\x00')[0].decode()
extra = hdr[0x260:0x260+1024].split(b'\x00')[0].decode()
expected = open('/var/tmp/tb371fc-211e-build/expected-cmdline-211e.txt').read()
print('header_version      =', struct.unpack_from('<I', hdr, 40)[0])
print('cmdline field bytes =', len(cmd), '(capacity 511 + NUL)')
print('extra_cmdline bytes =', len(extra), '(capacity 1024 + NUL)')
print('cmdline  field      =', cmd)
print('extra_cmdline field =', extra)
assert cmd + extra == expected, 'cmdline + extra_cmdline != intended cmdline'
assert cmd.startswith('earlycon=msm_geni_serial,0xa90000 ')
assert 'console=ttyGS0' in cmd
base_cmd = open('/var/tmp/tb371fc-211e-build/base.header').read().split('command line args: ')[1].splitlines()[0]
prefix = 'earlycon=msm_geni_serial,0xa90000 '
assert cmd + extra == prefix + base_cmd
assert (cmd + extra)[len(prefix):] == base_cmd, 'original cmdline not preserved verbatim'
print('OK: cmdline + extra_cmdline reconstructs the intended command line exactly')
print('OK: earlycon prefix is first; console=ttyGS0 preserved; the rest is byte-identical to 211')
print('NOTE: the v2 header splits the command line at 511 bytes; the tail that')
print('      lands in extra_cmdline is: %r' % extra)
PY

install -m0644 test-211e.img "$dst/test-211e.img"
install -m0644 header-diff-211-vs-211e.txt "$dst/boot-header-diff-211-vs-211e.txt"
install -m0644 expected-cmdline-211e.txt "$dst/expected-cmdline-211e.txt"
install -m0644 readback.header "$dst/unpack-211e.log"

echo "BUILD-211E: OK"
sha256sum "$dst/test-211e.img"
