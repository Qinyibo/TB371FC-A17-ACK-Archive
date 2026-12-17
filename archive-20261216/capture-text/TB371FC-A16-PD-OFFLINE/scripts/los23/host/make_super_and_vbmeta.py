#!/usr/bin/env python3
"""
Pure-Python Android super.img (liblp v10.0 + Android Sparse) and
AVB0 disabled vbmeta.img generator for Lenovo TB371FC UFS native boot.

Also supports patching the single mount_all fstab path inside system.raw
in-place (equal-length 14-byte path: /fstab.tb371fc -> /vendor/fstab0).
"""

import argparse
import hashlib
import shutil
import struct
import sys
from pathlib import Path

# --- AVB0 constants ---
AVB_MAGIC = b"AVB0"
AVB_FLAG_HASHTREE_DISABLED = 1 << 0
AVB_FLAG_VERIFICATION_DISABLED = 1 << 1

# --- liblp v10.0 constants ---
LP_PARTITION_RESERVED_BYTES = 4096
LP_METADATA_GEOMETRY_MAGIC = 0x616C4467
LP_METADATA_GEOMETRY_SIZE = 4096
LP_METADATA_HEADER_MAGIC = 0x414C5030
LP_METADATA_MAJOR_VERSION = 10
LP_METADATA_MINOR_VERSION = 0
LP_METADATA_HEADER_SIZE = 128
LP_TARGET_TYPE_LINEAR = 0
LP_TARGET_TYPE_ZERO = 1
LP_PARTITION_ATTR_READONLY = 1 << 0
LP_SECTOR_SIZE = 512
LP_BLOCK_SIZE = 4096
LP_ALIGNMENT = 1024 * 1024  # 1 MiB
LP_METADATA_MAX_SIZE = 65536
LP_SLOT_COUNT = 2
LP_SUPER_SIZE = 0x300000000  # 12 GiB (verified on TB371FC device01)

# --- Android Sparse constants ---
SPARSE_HEADER_MAGIC = 0xED26FF3A
SPARSE_HEADER_SIZE = 28
CHUNK_HEADER_SIZE = 12
CHUNK_TYPE_RAW = 0xCAC1
CHUNK_TYPE_DONT_CARE = 0xCAC3
MAX_RAW_CHUNK_BYTES = 64 * 1024 * 1024  # 64 MiB per sparse raw chunk


def make_disabled_vbmeta(out_path: Path) -> None:
    """Create a standard 64 KiB AVB0 vbmeta image with flags=3 (verification & hashtree disabled)."""
    header = bytearray(256)
    struct.pack_into(">4sII", header, 0, AVB_MAGIC, 1, 0)  # magic, ver 1.0
    # authentication_data_block_size = 0, auxiliary_data_block_size = 0
    # algorithm_type = 0 (NONE)
    # flags at offset 120 (uint32 big-endian)
    struct.pack_into(">I", header, 120, AVB_FLAG_HASHTREE_DISABLED | AVB_FLAG_VERIFICATION_DISABLED)
    release = b"avbtool 1.2.0-tb371fc-disabled"
    header[128:128 + len(release)] = release
    blob = bytes(header) + b"\x00" * (65536 - len(header))
    out_path.write_bytes(blob)
    print(f"Wrote {out_path} ({len(blob)} bytes, sha256={hashlib.sha256(blob).hexdigest()})")


def build_lp_geometry() -> bytes:
    body = struct.pack(
        "<II32sIII",
        LP_METADATA_GEOMETRY_MAGIC,
        52,
        b"\x00" * 32,
        LP_METADATA_MAX_SIZE,
        LP_SLOT_COUNT,
        LP_BLOCK_SIZE,
    )
    cksum = hashlib.sha256(body).digest()
    body = struct.pack(
        "<II32sIII",
        LP_METADATA_GEOMETRY_MAGIC,
        52,
        cksum,
        LP_METADATA_MAX_SIZE,
        LP_SLOT_COUNT,
        LP_BLOCK_SIZE,
    )
    assert len(body) == 52
    return body + b"\x00" * (LP_METADATA_GEOMETRY_SIZE - len(body))


def pack_name36(name: str) -> bytes:
    raw = name.encode("ascii")
    if len(raw) > 36:
        raise ValueError(f"Name too long: {name}")
    return raw + b"\x00" * (36 - len(raw))


def build_lp_metadata(part_specs: list[tuple[str, int, int]]) -> bytes:
    """
    part_specs: list of (name, start_sector, num_sectors)
    Returns a 65536-byte padded LpMetadata slot blob.
    """
    # Group 0: "default" (required by liblp), Group 1: "qti_dynamic_partitions_a"
    groups_data = b"".join([
        struct.pack("<36sIQ", pack_name36("default"), 0, 0),
        struct.pack("<36sIQ", pack_name36("qti_dynamic_partitions_a"), 0, LP_SUPER_SIZE - 4 * LP_ALIGNMENT),
    ])
    parts_data = b""
    extents_data = b""
    for idx, (name, start_sector, num_sectors) in enumerate(part_specs):
        parts_data += struct.pack(
            "<36sIIII",
            pack_name36(name),
            LP_PARTITION_ATTR_READONLY,
            idx,   # first_extent_index
            1,     # num_extents
            1,     # group_index = qti_dynamic_partitions_a
        )
        extents_data += struct.pack(
            "<QIQI",
            num_sectors,
            LP_TARGET_TYPE_LINEAR,
            start_sector,
            0,  # target_source = super block device 0
        )

    bdev_data = struct.pack(
        "<QIIQ36sI",
        LP_ALIGNMENT // LP_SECTOR_SIZE,  # first_logical_sector = 2048 (1 MiB)
        LP_ALIGNMENT,
        0,
        LP_SUPER_SIZE,
        pack_name36("super"),
        0,
    )

    off_parts = 0
    off_extents = off_parts + len(parts_data)
    off_groups = off_extents + len(extents_data)
    off_bdevs = off_groups + len(groups_data)
    tables = parts_data + extents_data + groups_data + bdev_data
    tables_cksum = hashlib.sha256(tables).digest()

    def make_hdr(hdr_cksum: bytes) -> bytes:
        h = struct.pack(
            "<IHHI32sI32sIIIIIIIIIIII",
            LP_METADATA_HEADER_MAGIC,
            LP_METADATA_MAJOR_VERSION,
            LP_METADATA_MINOR_VERSION,
            LP_METADATA_HEADER_SIZE,
            hdr_cksum,
            len(tables),
            tables_cksum,
            off_parts, len(part_specs), 52,
            off_extents, len(part_specs), 24,
            off_groups, 2, 48,
            off_bdevs, 1, 64,
        )
        assert len(h) == LP_METADATA_HEADER_SIZE
        return h

    hdr_zero = make_hdr(b"\x00" * 32)
    hdr_final = make_hdr(hashlib.sha256(hdr_zero).digest())
    blob = hdr_final + tables
    if len(blob) > LP_METADATA_MAX_SIZE:
        raise ValueError(f"Metadata too large: {len(blob)}")
    return blob + b"\x00" * (LP_METADATA_MAX_SIZE - len(blob))


def align_up(val: int, align: int) -> int:
    return (val + align - 1) & ~(align - 1)


def make_super_sparse(system_raw: Path, vendor_raw: Path, out_super: Path) -> None:
    sys_size = system_raw.stat().st_size
    vnd_size = vendor_raw.stat().st_size
    if sys_size % LP_BLOCK_SIZE != 0 or vnd_size % LP_BLOCK_SIZE != 0:
        raise ValueError("Input raw images must be 4096-byte aligned")

    sys_offset = LP_ALIGNMENT  # 1 MiB
    vnd_offset = align_up(sys_offset + sys_size, LP_ALIGNMENT)
    end_used = vnd_offset + vnd_size
    if end_used > LP_SUPER_SIZE:
        raise ValueError("Images exceed super partition size")

    part_specs = [
        ("system_a", sys_offset // LP_SECTOR_SIZE, sys_size // LP_SECTOR_SIZE),
        ("vendor_a", vnd_offset // LP_SECTOR_SIZE, vnd_size // LP_SECTOR_SIZE),
    ]
    print(f"LP layout: super={LP_SUPER_SIZE} bytes")
    for name, sec, nsec in part_specs:
        print(f"  {name}: offset={sec * 512} bytes ({sec} sectors), size={nsec * 512} bytes ({nsec} sectors)")

    # Build first 1 MiB metadata region
    geom = build_lp_geometry()
    meta_slot0 = build_lp_metadata(part_specs)
    meta_slot1 = build_lp_metadata([])  # empty B slot
    # Primary: reserved(4K) + geom(4K) + geom_bak(4K) + slot0(64K) + slot1(64K) + slot0_bak(64K) + slot1_bak(64K)
    meta_area = bytearray(LP_ALIGNMENT)
    pos = LP_PARTITION_RESERVED_BYTES
    meta_area[pos:pos + len(geom)] = geom
    pos += len(geom)
    meta_area[pos:pos + len(geom)] = geom
    pos += len(geom)
    for blob in (meta_slot0, meta_slot1, meta_slot0, meta_slot1):
        meta_area[pos:pos + len(blob)] = blob
        pos += len(blob)
    assert pos <= LP_ALIGNMENT

    # Assemble sparse chunks:
    # 1. RAW: meta_area (1 MiB)
    # 2. RAW chunks: system_raw
    # 3. DONT_CARE: gap between system_raw end and vnd_offset (if any)
    # 4. RAW chunks: vendor_raw
    # 5. DONT_CARE: remaining super up to LP_SUPER_SIZE
    chunks_meta: list[tuple[int, int]] = []  # (type, blocks)

    def count_raw_chunks(nbytes: int) -> int:
        return (nbytes + MAX_RAW_CHUNK_BYTES - 1) // MAX_RAW_CHUNK_BYTES

    total_chunks = 1  # meta_area
    total_chunks += count_raw_chunks(sys_size)
    gap_after_sys = vnd_offset - (sys_offset + sys_size)
    if gap_after_sys > 0:
        total_chunks += 1
    total_chunks += count_raw_chunks(vnd_size)
    tail_dont_care = LP_SUPER_SIZE - end_used
    if tail_dont_care > 0:
        total_chunks += 1

    total_blks = LP_SUPER_SIZE // LP_BLOCK_SIZE

    with out_super.open("wb") as out:
        # Sparse file header
        out.write(struct.pack(
            "<IHHHHIIII",
            SPARSE_HEADER_MAGIC,
            1, 0,
            SPARSE_HEADER_SIZE,
            CHUNK_HEADER_SIZE,
            LP_BLOCK_SIZE,
            total_blks,
            total_chunks,
            0,
        ))

        def write_raw_bytes(buf: bytes) -> None:
            assert len(buf) % LP_BLOCK_SIZE == 0
            out.write(struct.pack("<HHII", CHUNK_TYPE_RAW, 0, len(buf) // LP_BLOCK_SIZE, CHUNK_HEADER_SIZE + len(buf)))
            out.write(buf)

        def write_raw_file(src_path: Path, nbytes: int) -> None:
            rem = nbytes
            with src_path.open("rb") as src:
                while rem > 0:
                    take = min(rem, MAX_RAW_CHUNK_BYTES)
                    data = src.read(take)
                    assert len(data) == take
                    write_raw_bytes(data)
                    rem -= take

        def write_dont_care(nbytes: int) -> None:
            assert nbytes % LP_BLOCK_SIZE == 0
            out.write(struct.pack("<HHII", CHUNK_TYPE_DONT_CARE, 0, nbytes // LP_BLOCK_SIZE, CHUNK_HEADER_SIZE))

        write_raw_bytes(bytes(meta_area))
        write_raw_file(system_raw, sys_size)
        if gap_after_sys > 0:
            write_dont_care(gap_after_sys)
        write_raw_file(vendor_raw, vnd_size)
        if tail_dont_care > 0:
            write_dont_care(tail_dont_care)

    print(f"Wrote sparse {out_super} ({out_super.stat().st_size} bytes, chunks={total_chunks})")


def patch_system_raw_for_ufs(src: Path, dst: Path) -> None:
    old = b"mount_all /fstab.tb371fc --late"
    new = b"mount_all /vendor/fstab0 --late"
    assert len(old) == len(new)
    if src.resolve() != dst.resolve():
        print(f"Copying {src} -> {dst} ...")
        shutil.copyfile(src, dst)
    data = bytearray(dst.read_bytes())
    idx = data.find(old)
    if idx < 0:
        if data.find(new) >= 0:
            print(f"{dst} already patched for /vendor/fstab0")
            return
        raise RuntimeError(f"Could not find {old!r} in {dst}")
    if data.find(old, idx + 1) != -1:
        raise RuntimeError("Multiple occurrences found; refusing ambiguous patch")
    data[idx:idx + len(new)] = new
    dst.write_bytes(data)
    print(f"Patched {dst} at offset {idx}: {old.decode()} -> {new.decode()}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--system-raw", type=Path, required=True)
    ap.add_argument("--system-ufs-out", type=Path, required=True)
    ap.add_argument("--vendor-raw", type=Path, required=True)
    ap.add_argument("--super-out", type=Path, required=True)
    ap.add_argument("--vbmeta-out", type=Path, required=True)
    args = ap.parse_args()

    patch_system_raw_for_ufs(args.system_raw, args.system_ufs_out)
    make_disabled_vbmeta(args.vbmeta_out)
    make_super_sparse(args.system_ufs_out, args.vendor_raw, args.super_out)


if __name__ == "__main__":
    main()
