#!/bin/bash
set -euo pipefail
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
old=/var/tmp/tb371fc-ack-usb-erofs.1JmPaL
seed=/var/tmp/tb371fc-data-1g.fVj6Eq
original=/mnt/d/TB371FC-6.18-工程归档/05-共享镜像与构建输入/Linux-6.18或比较待核/Codex-Dot/outputs--tb371fc-microsd-20261129/构建产物/TB371FC-LOS23/data.raw
build=/var/tmp/ack-61865-build/out
stock=/var/tmp/tb371fc-overnight-20261128
mkbootimg=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
sysroot=/var/tmp/tb371fc-r108-kexec-recovery/arm64-kexec-tools/sysroot
host=/mnt/d/capture/test-174-ack-usb-data1g
work=$(mktemp -d /var/tmp/tb371fc-ack-usb-data1g.XXXXXX)
printf 'work=%s\n' "$work"
test "$(sha256sum "$original" | cut -d ' ' -f 1)" = 67bb43eeee88ce85f06e042accc80486666cc74f7973325c6794da5bf4235707
test "$(sha256sum "$old/tb371fc-android16-firststage.img" | cut -d ' ' -f 1)" = 074c8de95e79e762efd32c1ff804a5f122bede2724df9e138425478e011c6ad7
e2fsck -fn "$seed/data.raw"
mkdir "$work/"{original,smaller,payload,inputs}
trap 'mountpoint -q "$work/smaller" && umount "$work/smaller"; mountpoint -q "$work/original" && umount "$work/original"; true' EXIT
mount -t ext4 -o loop,ro,noload "$original" "$work/original"
mount -t ext4 -o loop,ro,noload "$seed/data.raw" "$work/smaller"
python3 - "$work" <<'PY'
from hashlib import file_digest
import os
from pathlib import Path
import stat
import sys
work = Path(sys.argv[1])
def describe(root):
    result = {}
    for path in [root, *root.rglob("*")]:
        st = path.lstat()
        xattrs = {name: os.getxattr(path, name, follow_symlinks=False)
                  for name in os.listxattr(path, follow_symlinks=False)}
        item = (st.st_mode, st.st_uid, st.st_gid, st.st_mtime_ns, xattrs)
        if stat.S_ISREG(st.st_mode):
            with path.open("rb") as handle:
                item += (st.st_size, file_digest(handle, "sha256").hexdigest())
        elif stat.S_ISLNK(st.st_mode):
            item += (os.readlink(path),)
        result[str(path.relative_to(root))] = item
    return result
old, new = describe(work / "original"), describe(work / "smaller")
mismatch = [name for name in sorted(old.keys() | new.keys()) if old.get(name) != new.get(name)]
if mismatch:
    sys.exit(f"Data mismatch: {mismatch}")
print(f"{len(old)} entries match: file hashes, sizes, types, modes, uid/gid, mtime and xattrs")
PY
umount "$work/smaller"
umount "$work/original"
test "$(sha256sum "$seed/data.raw" | cut -d ' ' -f 1)" = f2c4190489278cb6305b58eda942108d2e1298e307ab991e8d5b79210e3793c1
test "$(sha256sum "$seed/data.gz" | cut -d ' ' -f 1)" = 547a63b1f32386688465ba5512b1cce6bc76e2ffc56876976320b8b214069e6f
test "$(gzip -dc "$seed/data.gz" | sha256sum | cut -d ' ' -f 1)" = f2c4190489278cb6305b58eda942108d2e1298e307ab991e8d5b79210e3793c1
stage="$old/stage1/payload"
(cd "$stage"; sha256sum -c SHA256SUMS)
(cd "$work/inputs"; gzip -dc "$stage/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames init tb371fc-image-list)
cp "$stage/"{Image,board.dtb,cmdline} "$work/payload/"
mkdir "$host/inputs"
python3 - "$work" "$seed" "$host" <<'PY'
from hashlib import file_digest, sha256
from pathlib import Path
from shutil import copyfileobj
import re
import sys
work, seed, host = map(Path, sys.argv[1:])
source = seed / "data.gz"
size = source.stat().st_size
padded = (size + 4095) // 4096 * 4096
new_path = host / "data.gz.nbd"
with source.open("rb") as src, new_path.open("xb") as dst:
    sample = sha256(src.read(4096)).hexdigest()
    src.seek(0)
    copyfileobj(src, dst)
    dst.write(bytes(padded - size))
with new_path.open("rb") as handle:
    digest = file_digest(handle, "sha256").hexdigest()
raw_digest = "f2c4190489278cb6305b58eda942108d2e1298e307ab991e8d5b79210e3793c1"
init = work / "inputs/init"
old = init.read_text()
new, transfers = re.subn(r"stage_usb_image 2 3719 158015488 [0-9a-f]{64} fea9551f136d220c75da1f711cc8fad69e2a4207eaf214eac3ccf9c38c784928 data.gz.nbd",
    f"stage_usb_image 2 3719 {padded} {sample} {digest} data.gz.nbd", old)
new, expansions = re.subn(r"expand_usb_data 158011760 2147483648 67bb43eeee88ce85f06e042accc80486666cc74f7973325c6794da5bf4235707",
    f"expand_usb_data {size} 1073741824 {raw_digest}", new)
manifest = work / "inputs/tb371fc-image-list"
list_text, lists = re.subn(r"(?m)^data 158011760 67bb43eeee88ce85f06e042accc80486666cc74f7973325c6794da5bf4235707$",
    f"data {size} {raw_digest}", manifest.read_text())
if (transfers, expansions, lists) != (1, 1, 1):
    sys.exit(f"Unexpected source: {transfers}/{expansions}/{lists}")
init.write_text(new)
manifest.write_text(list_text)
(host / "images.sha256").write_text(
    "95c67d3bc20dfccf430e9f8dd869547a56966e1a35bdc19fdc3c60d38498fc21  system.raw\n"
    "84e3f26efc3ea894cff9e0fc2233ccc85fb1e284aa4d29bb70b617120d7ba021  vendor.raw\n"
    f"{digest}  data.gz.nbd\n")
print(f"data transport {padded} bytes sha256 {digest}; first 4096 sha256 {sample}")
PY
bash -n "$work/inputs/init"
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" "$stage/initramfs.cpio.gz" "$build/usr/gen_init_cpio" "$work/payload/initramfs.cpio.gz" \
    --replace "init=$work/inputs/init" --replace "tb371fc-image-list=$work/inputs/tb371fc-image-list"
cp "$work/inputs/"{init,tb371fc-image-list} "$host/inputs/"
cp /var/tmp/tb371fc-ack-wifi-gauge.qsyFmH/with-gauge/payload/memory-audit.json "$work/payload/"
(cd "$work/payload"; sha256sum Image board.dtb initramfs.cpio.gz cmdline > SHA256SUMS)
TB371FC_SOURCE_DISPLAY=tianma bash "$repo/scripts/build-tb371fc-r108-recovery-load-check.sh" --source-handoff \
  --reboot-helper "$old/stage1/bin/tb371fc-reboot" \
  "$old/unpacked/kernel" "$stock/recovery-backup.img" "$stock/probe-base/s1/bin/busybox" \
  "$build/usr/gen_init_cpio" "$mkbootimg" "$sysroot" "$work/payload" \
  "$work/tb371fc-android16-firststage.img" > "$work/pack.log" 2>&1 || { tail -30 "$work/pack.log"; exit 1; }
python3 -B "$mkbootimg/unpack_bootimg.py" --boot_img "$work/tb371fc-android16-firststage.img" \
  --out "$work/unpacked" > "$work/unpack.log"
grep -F 'boot image header version: 2' "$work/unpack.log"
for f in kernel dtb recovery_dtbo; do cmp "$work/unpacked/$f" "$old/unpacked/$f"; done
mkdir "$work/stage1" "$work/stage2"
(cd "$work/stage1"; gzip -dc "$work/unpacked/ramdisk" |
    cpio --quiet -idm --no-absolute-filenames 'payload/*' init bin/tb371fc-reboot)
(cd "$work/stage1/payload"; sha256sum -c SHA256SUMS)
for f in Image board.dtb cmdline; do cmp "$work/stage1/payload/$f" "$stage/$f"; done
cmp "$work/stage1/bin/tb371fc-reboot" "$old/stage1/bin/tb371fc-reboot"
grep -F '(/bin/busybox sleep 140; /bin/tb371fc-reboot; /bin/busybox reboot -f) &' "$work/stage1/init"
(cd "$work/stage2"; gzip -dc "$work/stage1/payload/initramfs.cpio.gz" | cpio --quiet -idm --no-absolute-filenames init tb371fc-image-list)
cmp "$work/stage2/init" "$work/inputs/init"
cmp "$work/stage2/tb371fc-image-list" "$work/inputs/tb371fc-image-list"
test "$(stat -c %s "$work/tb371fc-android16-firststage.img")" -le 104857600
cp "$work/tb371fc-android16-firststage.img" "$work/payload/SHA256SUMS" "$host/"
(cd "$host"; sha256sum tb371fc-android16-firststage.img | tee recovery.sha256)
