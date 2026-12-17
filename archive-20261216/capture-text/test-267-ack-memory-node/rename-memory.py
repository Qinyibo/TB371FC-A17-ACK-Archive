import ctypes
from pathlib import Path

out = Path('/mnt/d/capture/test-267-ack-memory-node')
base = out.parent / 'test-266-ack-board-id' / 'ack-board-b.dtb'
source = base.read_bytes()
lib = ctypes.CDLL('libfdt.so.1')
blob = ctypes.create_string_buffer(source, len(source))
lib.fdt_path_offset.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
lib.fdt_set_name.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_char_p]
node = lib.fdt_path_offset(blob, b'/memory@80000000')
assert node >= 0
assert lib.fdt_set_name(blob, node, b'memory') == 0
assert lib.fdt_pack(blob) == 0
size = int.from_bytes(blob.raw[4:8], 'big')
assert 40 <= size <= len(source)
with (out / 'ack-memory.dtb').open('xb') as f:
    f.write(blob.raw[:size])