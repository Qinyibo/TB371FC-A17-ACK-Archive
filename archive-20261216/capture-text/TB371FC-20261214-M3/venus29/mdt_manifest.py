"""Offline verification of the specific split Venus firmware for the pinned TB371FC."""
import hashlib
import os
from pathlib import Path
from struct import unpack_from
import subprocess

root = Path(os.environ["fw"])
dtb = Path(os.environ["job"])/"release/boot/after/dtb"
node = "/soc@0/video-codec@aa00000"
def fdt(*args):
    return subprocess.check_output(["fdtget", *args], text=True).strip()
relative = fdt(dtb,node,"firmware-name")
assert relative == "qcom/tb371fc/venus.mdt"
manifest = Path(os.environ["p"])/"migration/first-stage/firmware.sha256"
pins = {}
for row in manifest.read_text().splitlines():
    digest, dst = row.split()
    if not dst.startswith(("lib/firmware/qcom/tb371fc/venus.", "lib/firmware/qcom/sm8250/venus.")):
        continue
    name = Path(dst).relative_to("lib/firmware")
    payload = root/name
    assert hashlib.sha256(payload.read_bytes()).hexdigest() == digest, payload
    pins[str(name)] = digest
meta = (root/relative).read_bytes()
hdr = unpack_from("<16sHHIIIIIHHHHHH", meta)
ident,phoff,entsize,count=hdr[0],hdr[5],hdr[9],hdr[10]
assert ident[:6]==b"\x7fELF\x01\x01" and entsize==32 and phoff+count*entsize<=len(meta)
ph=[unpack_from("<8I",meta,phoff+i*entsize) for i in range(count)]
mhash=2<<24
mask=7<<24
assert ph[0][0]!=1
assert [i for i,p in enumerate(ph) if p[6]&mask==mhash]==[1]
assert ph[0][4]==phoff+entsize*count
assert ph[0][4]+ph[1][4]==len(meta)
print('DTS',node,relative)
print('Headers',count,'header bytes',ph[0][4],'packed metadata',ph[1][4],'mdt',len(meta))
required={relative}
total=0
for i,(kind,off,vaddr,addr,size,memsz,flags,align) in enumerate(ph):
    if kind!=1 or flags&mask==mhash or memsz==0 or size==0:continue
    assert size<=memsz and off+size>len(meta)
    name=relative[:-3]+f'b{i:02d}'
    assert (root/name).stat().st_size==size
    required.add(name)
    total+=size
    print(i,name,size)
assert required=={x for x in pins if x.startswith("qcom/tb371fc/")}
for name in required:
    assert pins[name]==pins[name.replace('tb371fc','sm8250')]
extra={x for x in pins if x.startswith("qcom/sm8250/")}-{f"qcom/sm8250/{Path(x).name}" for x in required}
assert extra=={'qcom/sm8250/venus.b00','qcom/sm8250/venus.b01'}
print('Extras on old generic path',sorted(extra))
print('Old entries',len(pins),sum((root/x).stat().st_size for x in pins),'new entries',len(required),total+len(meta))
Path('required.txt').write_text(''.join(f'{pins[n]}  firmware/{n}\n' for n in sorted(required)))
