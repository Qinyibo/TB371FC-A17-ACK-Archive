"""Replace only the payload bytes of the bootloader's known DTBO index 2."""
import hashlib
from pathlib import Path
from struct import pack_into, unpack_from

out = Path(__file__).resolve().parent
stock = (out.parent / 'test-195-normal-boot-dtbo-readback' / 'dtbo-a-original.img').read_bytes()
assert hashlib.sha256(stock).hexdigest() == 'd82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17'
assert len(stock) == 25165824
assert unpack_from('>8I', stock) == (0xd7b7ab1e, 4299963, 32, 32, 14, 32, 4096, 0)
entry_size, entry_start = unpack_from('>2I', stock, 32 + 2 * 32)
assert (entry_start, entry_size) == (431842, 502232)
entry = (out / 'entry-2.dtbo').read_bytes()
assert hashlib.sha256(entry).hexdigest() == '672678ad4e19241a5aaefd4dfaa02c193e26c99a5b8aa3f733d646175ad47044'
assert unpack_from('>2I', entry) == (0xd00dfeed, len(entry))
assert len(entry) < entry_size
entry = bytearray(entry.ljust(entry_size, b'\x00'))
pack_into('>I', entry, 4, entry_size)
end = entry_start + entry_size
image = stock[:entry_start] + entry + stock[end:]
assert len(image) == len(stock) and image[:entry_start] == stock[:entry_start] and image[end:] == stock[end:]
for name, blob in [('entry-2-padded.dtbo', entry), ('dtbo-a-entry2-control.img', image)]:
    with (out / name).open('xb') as stream:
        stream.write(blob)
    print(f'{hashlib.sha256(blob).hexdigest()}  {name}')