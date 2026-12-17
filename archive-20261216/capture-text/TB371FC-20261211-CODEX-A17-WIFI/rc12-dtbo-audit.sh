#!/usr/bin/env bash
set -euo pipefail
w=/var/tmp/tb371fc-rc12-power.zQUa4W
base="$w/dtb"
source=/mnt/d/WSL/A17-RC11/dtbo_a_RC12.img
sha256sum "$source"
python3 - "$source" "$w" <<'PY'
import pathlib, struct, sys
src=pathlib.Path(sys.argv[1]).read_bytes()
out=pathlib.Path(sys.argv[2])
magic,total,header,size,count,offset,page,version=struct.unpack_from(">8I", src)
assert magic == 0xd7b7ab1e
assert size == 32
print(hex(magic), total, header, size, count, offset, page, version)
for i in range(count):
    length,pos,ident,rev,*custom=struct.unpack_from(">8I", src, offset+i*size)
    assert pos+length <= total and src[pos:pos+4] == b"\xd0\x0d\xfe\xed"
    print(i,length,pos,hex(ident),hex(rev),[hex(val) for val in custom])
    (out / f"index-{i}.dtbo").write_bytes(src[pos:pos+length])
PY
for dt in "$w"/index-*.dtbo; do
    dtc -q -I dtb -O dts -o "$dt.dts" "$dt"
    printf '%s\n' "$dt"
    awk '/qcom,pm8150b-typec|qcom,pm8150b-charger|adc@3100|pmic@2|spmi@c440000|qcom,smb1396/{print NR ":" $0}' "$dt.dts" | head -n 16
done
fdtoverlay -i "$base" -o "$w/merged-index2.dtb" "$w/index-2.dtbo"
fdtget -l "$w/merged-index2.dtb" /soc@0/spmi@c440000/pmic@2