from pathlib import Path
import struct
import subprocess
import sys

source, output = map(Path, sys.argv[1:])
original = source.read_bytes()
magic, size, header_size, entry_size, count, offset, page, version = struct.unpack_from(">8I", original)
assert (magic, size, header_size, entry_size, count, offset, page, version) == (
    0xd7b7ab1e, len(original), 32, 32, 14, 32, 4096, 0
)
table_end = offset + entry_size * count
entries, overlays = bytearray(), bytearray()
for index in range(count):
    slot = offset + index * entry_size
    length, start, *ids = struct.unpack_from(">8I", original, slot)
    assert table_end <= start < start + length <= size
    stock_entry = output.parent / f"stock-{index}.dtbo"
    stock_entry.write_bytes(original[start:start+length])
    def root_prop(name, format_type):
        return subprocess.check_output(["fdtget", "-t", format_type, stock_entry, "/", name],
                                       text=True).strip()
    model = root_prop("model", "s")
    compatible = root_prop("compatible", "s").split()
    board = root_prop("qcom,board-id", "x").split()
    assert model and compatible and len(board) == 2
    def quote(s):
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    dts = ("/dts-v1/; /plugin/;\n/ {\n"
           f"    model = {quote(model)};\n"
           f"    compatible = {', '.join(map(quote, compatible))};\n"
           f"    qcom,board-id = <{' '.join('0x' + value for value in board)}>;\n"
           '    fragment@0 { target-path = "/"; __overlay__ {}; };\n};\n')
    entry = output.parent / f"safe-{index}.dtbo"
    subprocess.run(["dtc","-@","-I","dts","-O","dtb","-o",entry,"-"], input=dts, text=True, check=True)
    data = entry.read_bytes()
    entries += struct.pack(">8I",len(data),table_end+len(overlays),*ids)
    overlays += data
    print(index, model, compatible, board, ids)
with output.open("xb") as file:
    file.write(struct.pack(">8I",magic,table_end+len(overlays),header_size,entry_size,count,offset,page,version))
    file.write(entries)
    file.write(overlays)
