from pathlib import Path
from subprocess import check_output
import sys

vendor = Path(sys.argv[1])
candidate = Path(sys.argv[2])
here = Path(__file__).resolve().parent
progs = [vendor/'bin/hw/android.hardware.drm@1.3-service.widevine']
for line in (here/'wv-linker.log').read_text().splitlines():
    name = line.split('=>')[1].strip()
    if name == '[vdso]':
        continue
    if name.startswith('/vendor/'):
        progs.append(vendor / name[8:])
    else:
        progs.append(here/'wv-abi'/Path(name).name)
progs.append(vendor/'lib64/liboemcrypto.so')
def scan(elf):
    exports, imports = set(), set()
    for ln in check_output(['llvm-readelf','-W','--dyn-syms',elf],text=True).splitlines():
        row=ln.split()
        if len(row)<8 or row[4] not in ('GLOBAL','WEAK'):
            continue
        sym=row[7]
        if row[6]=='UND':
            if row[4]=='GLOBAL':
                imports.add(sym)
        elif row[5] in ('PROTECTED','DEFAULT'):
            exports.add(sym.replace('@@','@'))
            if '@@' in sym:
                exports.add(sym.split('@')[0])
    return exports,imports
data={f:scan(f) for f in progs+[candidate]}
for crypto in [vendor/'lib64/libcrypto.so',candidate]:
    load=[f for f in progs[:-1] if f.name!='libcrypto.so']+[crypto]
    defs=set.union(*(data[f][0] for f in load))
    print(crypto, len(load),'ELF')
    for f in load:
        if f.parent.name == "wv-abi": continue
        miss=data[f][1]-defs
        if miss: print(f.name, len(miss),sorted(miss)[:10])
    old=data[vendor/'lib64/libcrypto.so'][0]
    for f in [progs[-1],vendor/'lib64/libwvhidl.so']:
        missing=(data[f][1]&old)-data[crypto][0]
        print('lost crypto imports',f.name, sorted(missing))
