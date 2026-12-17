import ctypes
import struct
import sys

lib = ctypes.CDLL("liblz4.so.1")
decompress = lib.LZ4_decompress_safe
decompress.argtypes = (ctypes.c_char_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int)
decompress.restype = ctypes.c_int
buffer = ctypes.create_string_buffer(8 * 1024 * 1024)
with open(sys.argv[1], "rb") as src:
    if src.read(4) != b"\x02\x21\x4c\x18":
        raise SystemExit("expected LZ4 legacy archive")
    while header := src.read(4):
        if len(header) != 4:
            raise SystemExit("short LZ4 block header")
        size, = struct.unpack("<I", header)
        if size == 0x184C2102:
            continue
        if size == 0 and not src.read(1):
            break
        if not 0 < size <= len(buffer) + len(buffer) // 255 + 16:
            raise SystemExit("invalid LZ4 block size")
        block = src.read(size)
        if len(block) != size:
            raise SystemExit("truncated LZ4 block")
        count = decompress(block, buffer, size, len(buffer))
        if count < 0:
            raise SystemExit("invalid LZ4 block")
        sys.stdout.buffer.write(buffer.raw[:count])
