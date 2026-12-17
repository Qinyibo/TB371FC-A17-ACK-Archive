from pathlib import Path
import json
import struct

paths = [
    Path("/var/tmp/tb371fc-original-normal-boot.FjNg43/kernel"),
    Path("/var/tmp/tb371fc-190-ack-ufs.lwlMl1/readback/kernel"),
    Path("/var/tmp/tb371fc-183-fdt-compare.gYXLHF/original/kernel"),
]
for path in paths:
    with path.open("rb") as fd:
        head = fd.read(64)
    words = struct.unpack("<II6QII", head)
    print(json.dumps(dict(file=str(path), bytes=path.stat().st_size, magic=head[56:60].hex(),
                          instruction=f"{words[0]:#x}", text_offset=f"{words[2]:#x}",
                          image_size=f"{words[3]:#x}", flags=f"{words[4]:#x}",
                          first_bytes=head[:8].hex())))