#!/usr/bin/env python3
"""Unpack Android boot v2 firststage image and extract payload/* only. Read-only on the source img."""
import gzip, hashlib, io, os, struct, sys
from pathlib import Path

src = Path(r"D:\capture\test-156-touch-panel-follower-img\tb371fc-android16-firststage.img")
out = Path(r"D:\capture\_offline-vibrator-unpack-20261202")
out.mkdir(parents=True, exist_ok=True)

def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def unpack_boot(img: bytes):
    if img[:8] != b"ANDROID!":
        raise SystemExit(f"bad magic: {img[:8]!r}")
    # Android boot v0-v2 header at 0, v3+ different. Detect header_version at offset 40.
    kernel_size, kernel_addr, ramdisk_size, ramdisk_addr, second_size, second_addr, tags_addr, page_size, header_version = struct.unpack_from("<9I", img, 8)
    print(f"header_version={header_version} page_size={page_size} kernel_size={kernel_size} ramdisk_size={ramdisk_size}")
    if header_version >= 3:
        # v3: magic, kernel_size, ramdisk_size, os_version, header_size, page_size reserved? 
        # Actually v3 header: ANDROID! (8), kernel_size, ramdisk_size, os_version, header_size, reserved[4], header_version, cmdline...
        kernel_size, ramdisk_size, os_version, header_size = struct.unpack_from("<4I", img, 8)
        header_version = struct.unpack_from("<I", img, 40)[0]
        page_size = 4096
        print(f"v3+ reparse header_version={header_version} header_size={header_size} kernel_size={kernel_size} ramdisk_size={ramdisk_size}")
        off = header_size
        kernel = img[off:off+kernel_size]
        off = (off + kernel_size + page_size - 1) // page_size * page_size
        ramdisk = img[off:off+ramdisk_size]
    else:
        off = page_size
        kernel = img[off:off+kernel_size]
        off = (off + kernel_size + page_size - 1) // page_size * page_size
        ramdisk = img[off:off+ramdisk_size]
        # v2 may have dtb after second
        if header_version == 2:
            recovery_dtbo_size, recovery_dtbo_offset, header_size, dtb_size, dtb_addr = struct.unpack_from("<IQIIQ", img, 1632) if False else (None,)*5
            # offsets in standard mkbootimg v2: after id[8] at 1632? Let's use header fields at known v2 layout:
            # 0: magic8, 8: 9I as above, then name[16] os_version, cmdline...
            # v2 extra at offset 1632: recovery_dtbo_size(u32), recovery_dtbo_offset(u64), header_size(u32), dtb_size(u32), dtb_addr(u64)
            rec_size, rec_off, hdr_sz, dtb_size, dtb_addr = struct.unpack_from("<IQIIQ", img, 1632)
            print(f"v2 rec_dtbo={rec_size} dtb_size={dtb_size} header_size={hdr_sz}")
            off = (off + second_size + page_size - 1) // page_size * page_size
            # skip recovery dtbo pages if any
            if rec_size:
                off = (off + rec_size + page_size - 1) // page_size * page_size
            dtb = img[off:off+dtb_size] if dtb_size else b""
        else:
            dtb = b""
        return kernel, ramdisk, dtb
    return kernel, ramdisk, b""

data = src.read_bytes()
print("img sha256", hashlib.sha256(data).hexdigest(), "size", len(data))
kernel, ramdisk, dtb = unpack_boot(data)
(out / "stage1-kernel.bin").write_bytes(kernel)
(out / "stage1-ramdisk.img").write_bytes(ramdisk)
if dtb:
    (out / "stage1-dtb.bin").write_bytes(dtb)
print("stage1 kernel", len(kernel), "ramdisk", len(ramdisk), "dtb", len(dtb))

# ramdisk may be gzip, lz4, or raw cpio
rd = ramdisk
if rd[:2] == b"\x1f\x8b":
    rd = gzip.decompress(rd)
    print("ramdisk: gzip")
elif rd[:4] == b"\x02\x21\x4c\x18" or rd[:4] == b"\x04\x22\x4d\x18":
    raise SystemExit("lz4 ramdisk, need lz4")
else:
    print("ramdisk: maybe raw cpio, magic", rd[:6])

def parse_cpio(blob: bytes):
    entries = []
    pos = 0
    while pos + 110 <= len(blob):
        hdr = blob[pos:pos+110]
        if hdr[:6] not in (b"070701", b"070702"):
            # trailing padding
            break
        fields = [int(hdr[i:i+8], 16) for i in range(6, 110, 8)]
        ino, mode, uid, gid, nlink, mtime, filesize, devmaj, devmin, rdevmaj, rdevmin, namesize, check = fields
        name_start = pos + 110
        name = blob[name_start:name_start+namesize-1].decode("utf-8", "replace")
        payload_off = (name_start + namesize + 3) & ~3
        payload = blob[payload_off:payload_off+filesize]
        end = (payload_off + filesize + 3) & ~3
        if name == "TRAILER!!!":
            break
        entries.append((name, mode, payload))
        pos = end
    return entries

entries = parse_cpio(rd)
print("stage1 cpio entries", len(entries))
wanted = [e for e in entries if e[0].startswith("payload/")]
print("payload entries:")
paydir = out / "payload"
paydir.mkdir(exist_ok=True)
for name, mode, payload in wanted:
    dest = out / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(payload)
    print(f"  {name} {len(payload)} {hashlib.sha256(payload).hexdigest()} mode={mode:o}")

# list all stage1 names
(out / "stage1-cpio-list.txt").write_text("\n".join(e[0] for e in entries), encoding="utf-8")
print("wrote", out)
