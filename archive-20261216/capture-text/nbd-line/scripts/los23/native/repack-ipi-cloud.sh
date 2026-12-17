#!/usr/bin/env bash
set -euo pipefail

project=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
previous=$(realpath "${1:?supply the device01 IPI build directory}")
tianma=$(realpath "${2:?supply the prior Tianma hardware run}")
output=${3:?supply a new output directory}
mode=${4:?supply ncm-detach, ncm-kmsg, ncm-kmsg-w, ncm-kmsg-w-backtrace or bdev-probe}
experiment=$(realpath "${5:?supply the pinned research init fragment or probe script}")
case "$mode" in
    ncm-detach|ncm-kmsg|ncm-kmsg-w|ncm-kmsg-w-backtrace|bdev-probe) ;;
    *) printf 'Unknown experiment: %s\n' "$mode" >&2; exit 2 ;;
esac

cloud=$(realpath "$tianma/../..")
mkbootimg=$cloud/tool-cache/mkbootimg-167f905b0c2bf311fedb039e8b30840176750ae8/repo-github-mirror
sysroot=$cloud/tool-cache/noble-arm64-r108/sysroot
cpio=$tianma/linux/out/usr/gen_init_cpio

mkdir "$output"
cd "$output"
output=$PWD
mkdir payload transfer
cp "$previous/payload/"{Image,board.dtb,cmdline,memory-audit.json} payload/
if [[ "$mode" == ncm-kmsg* ]]; then
    "${TB371FC_CROSS_CC:-aarch64-linux-gnu-gcc-12}" -static -s -O2 -Wall -Wextra -Werror \
        "$project/scripts/los23/native/guard.c" -o guard
fi
if [ "$mode" = bdev-probe ]; then
    for cpu in {0..7}; do
        mkdir -p "tree/cpu$cpu"
        for file in {1..400}; do
            : > "tree/cpu$cpu/file$file"
        done
    done
    mke2fs -q -t ext4 -F -b 4096 -N 4096 -O ^has_journal -E lazy_itable_init=0 \
        -d tree fixture.raw 32M
    e2fsck -fn fixture.raw
    sha256sum fixture.raw > transfer/fixture.sha256
fi

python3 - "$previous" "$output" "$mode" "$experiment" <<'PY'
from pathlib import Path
import sys

previous, output = map(Path, sys.argv[1:3])
mode = sys.argv[3]
experiment = Path(sys.argv[4])
init = (previous / "init").read_text()
entries = (previous / "files").read_text()


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"Expected one repack anchor: {before!r}")
    return text.replace(before, after)


entries = replace_once(entries, "file /init init 0755 0 0",
                       f"file /init {output / 'init'} 0755 0 0")
if mode != "bdev-probe":
    init = replace_once(init, "/bin/tb371fc-android-guard relay &\n",
                        "/bin/tb371fc-android-guard relay &\nrelay_pid=$!\n")
    dhcp_stop = '"$bb" kill "$dhcp_pid" 2>/dev/null || :\nwait "$dhcp_pid" 2>/dev/null || :\n'
    init = replace_once(init, dhcp_stop, "")
    before = 'done < /tb371fc-image-list\n'
    # The research fragment names this configfs path ncm_function.
    fragment = experiment.read_text().replace('"$ncm_function"', '"$ncm"')
    if mode.startswith("ncm-kmsg"):
        relay = mode.replace("ncm-", "relay-", 1)
        fragment = replace_once(fragment, "/bin/tb371fc-android-guard relay &\n",
                                f"/bin/tb371fc-android-guard {relay} &\n")
        entries = replace_once(entries, "file /bin/tb371fc-android-guard guard 0755 0 0",
                               f"file /bin/tb371fc-android-guard {output / 'guard'} 0755 0 0")
    init = replace_once(init, before, before + dhcp_stop + fragment.rstrip() + "\n")
else:
    guard = "/bin/tb371fc-android-guard prepare > /dev/kmsg 2>&1 || stop 'test storage is not read-only'\n"
    start, anchor, _ = init.partition(guard)
    if not anchor:
        raise ValueError("Missing read-only storage guard")
    begin = start.index("ncm=$gadget/functions/ncm.usb0\n")
    end = start.index('log "CDC ACM bound', begin)
    bind = 'write_attribute "$gadget/UDC" "${udc##*/}"\n\n'
    init = start[:begin] + bind + start[end:] + anchor + """\
log 'CDC-only probe, no runtime image transfer'
if /bin/tb371fc-bdev-probe 2>/dev/kmsg; then
    abort_transfer 'RAM block probe complete'
else
    abort_transfer 'RAM block probe failed'
fi
"""
    entries += (f"file /bin/tb371fc-bdev-probe {experiment} 0755 0 0\n"
                f"file /tb371fc-bdev-fixture.raw {output / 'fixture.raw'} 0444 0 0\n")

(output / "init").write_text(init)
(output / "files").write_text(entries)
PY

bash -n init
(cd "$previous"; "$cpio" -t 0 "$output/files") | gzip -n -9 > payload/initramfs.cpio.gz
python3 - "$project" "$previous/payload/initramfs.cpio.gz" payload/initramfs.cpio.gz "$mode" <<'PY' \
    > transfer/initramfs-members.txt
import gzip
import hashlib
from pathlib import Path
import runpy
import sys

project, previous, current = map(Path, sys.argv[1:4])
mode = sys.argv[4]
entries = runpy.run_path(str(project / "scripts/repack-tb371fc-kexec-ram.py"))["newc_entries"]


def manifest(path):
    archive = gzip.decompress(path.read_bytes())
    return {name: archive[header:header + 110] + hashlib.sha256(archive[start:start + size]).digest()
            for name, header, start, size, _ in entries(archive) if name != b"TRAILER!!!"}


old, new = manifest(previous), manifest(current)
changed = {name for name in old.keys() | new.keys() if old.get(name) != new.get(name)}
expected = {b"init"}
if mode == "bdev-probe":
    expected.update({b"bin/tb371fc-bdev-probe", b"tb371fc-bdev-fixture.raw"})
if mode.startswith("ncm-kmsg"):
    expected.add(b"bin/tb371fc-android-guard")
if changed != expected:
    raise ValueError(f"Unexpected initramfs member differences: {sorted(changed)}")
for name in sorted(changed):
    print(name.decode())
PY
diff -U0 --label baseline/init --label experiment/init "$previous/init" init > transfer/init.diff || [ "$?" -eq 1 ]
(cd payload; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0="$mkbootimg"
export TB371FC_STAGE1_CAPTURE=0 TB371FC_SOURCE_DISPLAY=tianma
image=$PWD/transfer/tb371fc-android16-firststage.img
bash "$tianma/project/scripts/build-tb371fc-r108-recovery-load-check.sh" \
    --source-handoff --reboot-helper "$tianma/linux/tb371fc-reboot" \
    "$tianma/recovery/pinned-v37/kernel" \
    "$cloud/runs/recovery-package-20261128/input/recovery-a-full-rollback.img" \
    "$sysroot/usr/bin/busybox" "$cpio" "$mkbootimg" "$sysroot" "$PWD/payload" "$image"
python3 "$project/scripts/extract-tb371fc-qemu-inputs.py" "$image" readback
for name in Image board.dtb initramfs.cpio.gz cmdline; do
    cmp "payload/$name" "readback/$name"
done
(cd transfer; sha256sum tb371fc-android16-firststage.img > recovery.sha256)
cp payload/SHA256SUMS transfer/stage2.sha256
cp "$previous/transfer/"{images.sha256,transport.sha256} transfer/
