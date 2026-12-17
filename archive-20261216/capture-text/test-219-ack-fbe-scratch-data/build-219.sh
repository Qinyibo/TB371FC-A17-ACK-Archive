#!/bin/bash
set -euo pipefail
dst=/mnt/d/capture/test-219-ack-fbe-scratch-data
repo=/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification
image=/mnt/d/capture/test-215-ack-scratch-metadata-fbe/test-215.img
vendor=/mnt/d/capture/test-186-ufs-recovery-audit/vendor.img
tools=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
gen=/var/tmp/ack-61865-build/out/usr/gen_init_cpio
work=$(mktemp -d /var/tmp/tb371fc-219.XXXXXX)
cd "$work"
for d in old upper overlay work readback unpack check; do mkdir "$d"; done
cleanup() {
    for d in readback overlay old; do
        if mountpoint -q "$work/$d"; then umount "$work/$d"; fi
    done
}
trap cleanup EXIT
printf '%s  %s\n' 417b13d58c2a9702187281fc39ad7a3180c88effc0acd6ff95c756392d0bbebe "$image" \
    f0aa7f96c915b6d01731d05f4722cba157a06dbbb1970550b9fb24b7b1886c76 "$vendor" | sha256sum -c -
mount -t erofs -o ro,loop "$vendor" old
python3 -B - <<'PY'
import os
import shutil
shutil.copystat("old", "upper")
os.chown("upper", os.stat("old").st_uid, os.stat("old").st_gid)
PY
mount -t overlay overlay -o "lowerdir=$work/old,upperdir=$work/upper,workdir=$work/work" overlay
python3 -B - <<'PY'
from pathlib import Path
import os

vendor_fstabs = [Path("overlay/etc") / name for name in ("fstab.qcom", "fstab.tb371fc")]
before = vendor_fstabs[0].read_bytes()
assert before == vendor_fstabs[1].read_bytes()
rows = before.splitlines(keepends=True)
indices = [i for i, row in enumerate(rows) if row.split()[:2] == [b"/dev/block/by-name/userdata", b"/data"]]
assert len(indices) == 1
i = indices[0]
source, mount, kind, options, flags = rows[i].split()
assert kind == b"f2fs"
assert flags == b"latemount,wait,fileencryption=aes-256-xts:aes-256-cts:v2,metadata_encryption=aes-256-xts,keydirectory=/metadata/vold/tb371fc/metadata_encryption"
rows[i] = b" ".join([b"/dev/block/loop6", mount, kind, options, flags + b",formattable"]) + b"\n"
vendor_fstabs[0].write_bytes(b"".join(rows))
vendor_fstabs[1].unlink()
os.link(vendor_fstabs[0], vendor_fstabs[1])
PY
mkfs.erofs --quiet --preserve-mtime -zlz4 --mount-point=/vendor vendor-219.img overlay
mount -t erofs -o ro,loop vendor-219.img readback
python3 -B - <<'PY'
from pathlib import Path
from hashlib import file_digest
import os
import stat

def inventory(root):
    entries = {"": (root, os.lstat(root))}
    for parent, dirs, files in os.walk(root):
        for name in dirs + files:
            p = Path(parent) / name
            entries[str(p.relative_to(root))] = (p, os.lstat(p))
    return entries

old, new = inventory(Path("old")), inventory(Path("readback"))
assert old.keys() == new.keys()
differences = []
for name, (a, ainfo) in old.items():
    b, binfo = new[name]
    assert (ainfo.st_mode, ainfo.st_uid, ainfo.st_gid) == (binfo.st_mode,binfo.st_uid,binfo.st_gid), name
    attrs = sorted(os.listxattr(a, follow_symlinks=False))
    assert attrs == sorted(os.listxattr(b, follow_symlinks=False)), name
    assert all(os.getxattr(a,k,follow_symlinks=False) == os.getxattr(b,k,follow_symlinks=False) for k in attrs), name
    if stat.S_ISLNK(ainfo.st_mode):
        assert os.readlink(a) == os.readlink(b), name
    elif stat.S_ISREG(ainfo.st_mode):
        with a.open("rb") as astream, b.open("rb") as bstream:
            if file_digest(astream,"sha256").digest() != file_digest(bstream,"sha256").digest():
                differences.append(name)
    elif not stat.S_ISDIR(ainfo.st_mode):
        assert ainfo.st_rdev == binfo.st_rdev, name
assert sorted(differences) == ["etc/fstab.qcom","etc/fstab.tb371fc"], differences
assert os.stat("readback/etc/fstab.qcom").st_ino == os.stat("readback/etc/fstab.tb371fc").st_ino
print(f"vendor inventory verified: {len(old)} entries; only {sorted(differences)} changed")
PY
cp readback/etc/fstab.tb371fc "$dst/vendor-fstab.tb371fc"
python3 -B "$tools/unpack_bootimg.py" --boot_img "$image" --out unpack > source.header
(cd check; gzip -dc ../unpack/ramdisk | cpio --quiet -idm --no-absolute-filenames init)
python3 -B - <<'PY'
from pathlib import Path
init = Path("check/init").read_text()
anchor = 'log "TB371FC_NATIVE_SCRATCH_METADATA dev=loop7 backing=$metadata_backing ro=$metadata_ro"\n'
assert init.count(anchor) == 1
setup = r"""
scratch_data=/tb371fc-test-data.img
data_loop=/sys/class/block/loop6
[ -r "$data_loop/dev" ] || stop 'scratch data loop unavailable'
[ ! -e "$data_loop/loop/backing_file" ] || stop 'scratch data loop busy'
[ ! -e "$scratch_data" ] || stop 'scratch data backing already exists'
"$bb" dd if=/dev/zero of="$scratch_data" bs=1 count=0 seek=1073741824 || stop 'scratch data allocation failed'
IFS=: read -r data_major data_minor < "$data_loop/dev" || stop 'scratch data dev number unavailable'
"$bb" mknod /dev/tb371fc-data-loop b "$data_major" "$data_minor" || stop 'scratch data mknod failed'
"$bb" losetup /dev/tb371fc-data-loop "$scratch_data" || stop 'scratch data attach failed'
read -r data_backing < "$data_loop/loop/backing_file" || stop 'scratch data backing unavailable'
read -r data_ro < "$data_loop/ro" || stop 'scratch data mode unavailable'
read -r data_sectors < "$data_loop/size" || stop 'scratch data capacity unavailable'
[ "$data_backing" = "$scratch_data" ] && [ "$data_ro" = 0 ] && [ "$data_sectors" = 2097152 ] || stop 'scratch data identity mismatch'
log "TB371FC_NATIVE_SCRATCH_DATA dev=loop6 backing=$data_backing ro=$data_ro sectors=$data_sectors"
"""
Path("init").write_text(init.replace(anchor, anchor+setup))
PY
sh -n init
aarch64-linux-gnu-gcc -O2 -static -s -Wall -Wextra -Werror -DTB371FC_RETURN_AT=14 \
    "$repo/tools/ack-workflow/android-guard.c" -o guard
python3 -B "$repo/tools/ack-workflow/repack-initramfs.py" unpack/ramdisk "$gen" ramdisk.gz \
    --replace init=init --replace bin/tb371fc-android-guard=guard
cmdline=$(sed -n 's/^command line args: //p' source.header)
python3 -B "$tools/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel unpack/kernel --dtb unpack/dtb --ramdisk ramdisk.gz --cmdline "$cmdline" --output test-219.img
python3 -B "$tools/unpack_bootimg.py" --boot_img test-219.img --out final > "$dst/unpack.log"
cmp final/kernel unpack/kernel
cmp final/dtb unpack/dtb
cmp final/ramdisk ramdisk.gz
diff -u <(sed '/^ramdisk size:/d' source.header) <(sed '/^ramdisk size:/d' "$dst/unpack.log")
test "$(stat -c %s test-219.img)" -le 104857600
test "$(stat -c %s vendor-219.img)" -le 899739648
install -m0644 test-219.img vendor-219.img "$dst"
(cd "$dst"; sha256sum test-219.img vendor-219.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
