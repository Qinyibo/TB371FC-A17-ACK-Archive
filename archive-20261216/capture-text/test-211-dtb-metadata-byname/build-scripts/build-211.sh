#!/bin/bash
# Build test-211.img : ACK boot image with exactly one variable changed
# relative to test-206.img -> the device tree property
#   /firmware/android/fstab/metadata/dev
# is set to /dev/block/by-name/metadata (test-208 used the wrong
# /dev/block/sda11).
#
# kernel / ramdisk / cmdline and every other byte of the device tree are
# inherited unchanged from test-206.img.
set -euo pipefail

dst=/mnt/d/capture/test-211-dtb-metadata-byname
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
src206=/mnt/d/capture/test-206-direct-ack-vbmeta-uevents
src208=/mnt/d/capture/test-208-dtb-metadata-first-stage
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
here=/mnt/c/Users/<HOSTUSER>/.minimax/sessions/mvs_5702876420c34bcab75e7c410a386764/workspace
work=/var/tmp/tb371fc-211-build

rm -rf "$work"; mkdir -p "$work" "$dst"; cd "$work"

# ---------------------------------------------------------------- baseline
python3 -B "$tools/unpack_bootimg.py" --boot_img "$src206/test-206.img" --out base > base.header
cp base/dtb dtb206.dtb

# test-208's board.dtb was verified byte-identical to the dtb embedded in
# test-208.img, and its fdtdump differs from test-206's only by the added
# /firmware/android/fstab/metadata node.  Reusing it means the single
# variable is literally one property value.
cp "$src208/board.dtb" dtb208.dtb
cp dtb208.dtb dtb211.dtb

node=/firmware/android/fstab/metadata
fdtput -t s dtb211.dtb "$node" dev /dev/block/by-name/metadata

# ---------------------------------------------------------------- assertions
test "$(fdtget -ts dtb211.dtb "$node" dev)" = "/dev/block/by-name/metadata"
test "$(fdtget -ts dtb211.dtb "$node" type)" = "ext4"
test "$(fdtget -ts dtb211.dtb "$node" fsmgr_flags)" = "wait,first_stage_mount"
test "$(fdtget -ts dtb211.dtb "$node" mnt_flags)" = "noatime,nosuid,nodev"
if fdtget -ts dtb211.dtb "$node" parts >/dev/null 2>&1; then
    echo "FAIL: $node must not carry a parts property (it would become metadata_a)"
    exit 1
fi
# no other fstab node may mention metadata either
for n in $(fdtget -l dtb211.dtb /firmware/android/fstab); do
    if [ "$n" != metadata ]; then
        case "$(fdtget -ts dtb211.dtb /firmware/android/fstab/$n parts 2>/dev/null || :)" in
            *metadata*) echo "FAIL: parts of fstab/$n mentions metadata"; exit 1 ;;
        esac
    fi
done

# ---------------------------------------------------------------- cmdline
cmdline=$(sed -n 's/^command line args: //p' base.header)
test -n "$cmdline"
test -z "$(sed -n 's/^additional command line args: //p' base.header)"

# ---------------------------------------------------------------- build
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel base/kernel --dtb dtb211.dtb --ramdisk base/ramdisk \
    --cmdline "$cmdline" --output test-211.img

# ---------------------------------------------------------------- readback
python3 -B "$tools/unpack_bootimg.py" --boot_img test-211.img --out readback > readback.header
cmp base/kernel  readback/kernel
cmp base/ramdisk readback/ramdisk
cmp dtb211.dtb   readback/dtb
test "$(sed -n 's/^command line args: //p' readback.header)" = "$cmdline"

# header fields other than the dtb size must match test-206 exactly
sed -e 's/^dtb size: .*/dtb size: <varies>/' base.header    > hdr206.norm
sed -e 's/^dtb size: .*/dtb size: <varies>/' readback.header > hdr211.norm
if ! diff -u hdr206.norm hdr211.norm > header-diff-206-vs-211.txt; then
    echo "FAIL: boot header differs beyond the dtb size"; cat header-diff-206-vs-211.txt; exit 1
fi

# ---------------------------------------------------------------- dtb diffs
fdtdump dtb206.dtb > dump206.txt
fdtdump dtb211.dtb > dump211.txt
fdtdump dtb208.dtb > dump208.txt

cat > expected-added-206-vs-211.txt <<'EOF'
                metadata {
                    fsmgr_flags = "wait,first_stage_mount";
                    mnt_flags = "noatime,nosuid,nodev";
                    type = "ext4";
                    dev = "/dev/block/by-name/metadata";
                };
EOF

python3 "$here/dtbdiff.py" dump206.txt dump211.txt \
    --expect-removed 0 --expect-added 6 \
    --expect-added-file expected-added-206-vs-211.txt \
    > dtbdiff-206-vs-211.txt || { cat dtbdiff-206-vs-211.txt; exit 1; }

cat > expected-removed-208-vs-211.txt <<'EOF'
                    dev = "/dev/block/sda11";
EOF
cat > expected-added-208-vs-211.txt <<'EOF'
                    dev = "/dev/block/by-name/metadata";
EOF
python3 "$here/dtbdiff.py" dump208.txt dump211.txt \
    --expect-removed 1 --expect-added 1 \
    --expect-removed-file expected-removed-208-vs-211.txt \
    --expect-added-file expected-added-208-vs-211.txt \
    > dtbdiff-208-vs-211.txt || { cat dtbdiff-208-vs-211.txt; exit 1; }

# ---------------------------------------------------------------- deliver
install -m0644 test-211.img       "$dst/test-211.img"
install -m0644 dtbdiff-206-vs-211.txt "$dst/dtb-content-diff-206-vs-211.txt"
install -m0644 dtbdiff-208-vs-211.txt "$dst/dtb-content-diff-208-vs-211.txt"
install -m0644 header-diff-206-vs-211.txt "$dst/boot-header-diff-206-vs-211.txt" 2>/dev/null || :
install -m0644 expected-added-206-vs-211.txt "$dst/expected-added-206-vs-211.txt"
install -m0644 readback.header "$dst/unpack-211.log"
install -m0644 "$src206/test-206.img" /dev/null 2>/dev/null || :
cp "$src206/build.sh" "$dst/build-211.sh" 2>/dev/null || true

echo "BUILD-211: OK"
sha256sum "$dst/test-211.img"
