#!/bin/bash
# Build test-211m.img : test-211.img with exactly one variable changed ->
# the initramfs.  The ramdisk /init gains an "ACK211 early boot marker"
# block that writes the 16 byte signature ACK211MARKER0001 to byte offset
# 8388352 (0x7FFE00) of the logfs partition, as the first thing the
# initramfs init does once /sys is mounted and before the USB CDC gadget is
# created.  Kernel, device tree and command line stay byte-for-byte
# identical to test-211.img.
set -euo pipefail

dst=/mnt/d/capture/test-211-dtb-metadata-byname
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
here=/mnt/c/Users/<HOSTUSER>/.minimax/sessions/mvs_5702876420c34bcab75e7c410a386764/workspace
work=/var/tmp/tb371fc-211m-build

rm -rf "$work"; mkdir -p "$work"; cd "$work"

python3 -B "$tools/unpack_bootimg.py" --boot_img "$dst/test-211.img" --out base > base.header
cmdline=$(sed -n 's/^command line args: //p' base.header)
test -n "$cmdline"
test -z "$(sed -n 's/^additional command line args: //p' base.header)"

# ------------------------------------------------------------ ramdisk -> cpio
gzip -dc base/ramdisk > base.cpio

# --------------------------------------------- validate the cpio round trip
python3 "$here/cpio-replace.py" --archive base.cpio --name init --extract-to init.orig
python3 "$here/cpio-replace.py" --archive base.cpio --name init --content init.orig --out roundtrip.cpio --check-mode preserve
if ! cmp base.cpio roundtrip.cpio; then
    echo "FAIL: cpio round trip is not byte identical"; exit 1
fi
echo "cpio round trip: byte identical (parser/writer validated)"

# ------------------------------------------------------------ patch the init
python3 "$here/patch-init.py" --src init.orig --block "$here/ack211-marker-block.sh" --out init.new
sh -n init.orig 2>/dev/null && echo "original /init: POSIX sh syntax OK" || echo "original /init: sh -n reported (baseline)"
sh -n init.new  && echo "patched  /init: POSIX sh syntax OK"  || { echo "FAIL: patched /init has a syntax error"; exit 1; }

grep -q 'ACK211MARKER0001' init.new || { echo "FAIL: signature missing"; exit 1; }
grep -q 'ack_marker_write || :' init.new || { echo "FAIL: call site missing"; exit 1; }

# ------------------------------------------------------------ rebuild the cpio
python3 "$here/cpio-replace.py" --archive base.cpio --name init --content init.new --out patched.cpio
python3 "$here/cpio-manifest.py" base.cpio   > manifest-211.txt
python3 "$here/cpio-manifest.py" patched.cpio > manifest-211m.txt
grep -v '^#' manifest-211.txt   | cut -f1 > names-211.txt
grep -v '^#' manifest-211m.txt  | cut -f1 > names-211m.txt
if ! diff -u names-211.txt names-211m.txt > /dev/null; then
    echo "FAIL: cpio member list changed"; diff -u names-211.txt names-211m.txt; exit 1
fi
# every member except 'init' must be byte identical
paste <(grep -v '^#' manifest-211.txt) <(grep -v '^#' manifest-211m.txt) |
    awk -F'\t' '$1 != "init" && $4 != $8 { print "DIFFERS: " $1; bad=1 } END { exit bad }' \
    > cpio-member-diff.txt || { cat cpio-member-diff.txt; echo "FAIL: a member other than init changed"; exit 1; }
echo "cpio members: identical list, only 'init' differs"
{
    echo "# ramdisk cpio member diff: test-211 ramdisk -> test-211m ramdisk"
    echo "# member names are identical; only the content digest of 'init' changes."
    paste <(grep -v '^#' manifest-211.txt) <(grep -v '^#' manifest-211m.txt) |
        awk -F'\t' '{ if ($1 == "init") printf "%s\t%s\t%s\t%s\t%s\n", $1, $2, $3, "sha256:" $4, "sha256:" $8; else printf "%s\t%s\t%s\t%s\t%s\n", $1, $2, $3, $4, $8 }'
} > ramdisk-cpio-diff.txt

# ------------------------------------------------------------ gzip the ramdisk
gzip -n -9 -c patched.cpio > ramdisk.new
echo "gzip header (old): $(xxd -l 10 -p base/ramdisk)"
echo "gzip header (new): $(xxd -l 10 -p ramdisk.new)"

# ------------------------------------------------------------ build
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb base/dtb --ramdisk ramdisk.new \
    --cmdline "$cmdline" --output test-211m.img

python3 -B "$tools/unpack_bootimg.py" --boot_img test-211m.img --out readback > readback.header
cmp base/kernel readback/kernel
cmp base/dtb    readback/dtb
cmp ramdisk.new readback/ramdisk
if cmp -s base/ramdisk readback/ramdisk; then
    echo "FAIL: the ramdisk did not change"; exit 1
fi
test "$(sed -n 's/^command line args: //p' readback.header)" = "$cmdline"

# the patched init must survive the round trip through the image
mkdir -p verify && cd verify
gzip -dc ../readback/ramdisk | cpio -idm --no-absolute-filenames >/dev/null 2>&1
grep -q 'ACK211MARKER0001' init || { echo "FAIL: marker missing in the image ramdisk"; exit 1; }
cd "$work"

install -m0644 test-211m.img "$dst/test-211m.img"
install -m0644 ramdisk-cpio-diff.txt "$dst/ramdisk-cpio-diff-211-vs-211m.txt"
install -m0644 init.new "$dst/init-211m-patched.txt"
install -m0644 readback.header "$dst/unpack-211m.log"

echo "BUILD-211M: OK"
sha256sum "$dst/test-211m.img"
