#!/usr/bin/env bash
set -euo pipefail
w=$(cat /mnt/d/capture/test-255-ufs-wlan/work-path)
python3 -B - "$w/old/dtb" /mnt/d/capture/test-253-ack-splash-log-primary/runtime.dtb /mnt/d/capture/test-241-smb5-board-audit/stock-twrp-live.dtb <<'PY'
import pathlib, struct, subprocess, sys
start, end = 0x1d3000000, 0x1d8000000

def get(*args):
    return subprocess.run(["fdtget", *args], text=True, capture_output=True).stdout.split()

def scalar(cells):
    result = 0
    for cell in cells:
        result = (result << 32) | int(cell, 16)
    return result

def ranges(file,node,addr=2,bits=2):
    data=get("-tx",file,node,"reg")
    stride=addr+bits
    if len(data)%stride:
        raise ValueError((node,data))
    for i in range(0,len(data),stride):
        yield scalar(data[i:i+addr]),scalar(data[i+addr:i+stride])

def hit(base,size):
    return base<end and start<base+size

def spans(file,parent,select):
    addr=scalar(get("-tx",file,parent,"#address-cells")) or 2
    bits=scalar(get("-tx",file,parent,"#size-cells")) or 2
    for node in get("-l",file,parent):
        if select(node):
            path=parent.rstrip("/")+"/"+node
            for base,size in ranges(file,path,addr,bits):
                if hit(base,size):
                    print(f"{path} {base:#x}..{base+size-1:#x} props={','.join(get('-p',file,path))}")

for file in sys.argv[1:]:
    print(file)
    spans(file,"/",lambda n:n=="memory" or n.startswith("memory@"))
    spans(file,"/reserved-memory",lambda n:True)
    data=pathlib.Path(file).read_bytes()
    i,=struct.unpack_from(">I",data,16)
    while True:
        base,size=struct.unpack_from(">QQ",data,i)
        i+=16
        if not base and not size:
            break
        if hit(base,size):
            print(f"memreserve {base:#x}..{base+size-1:#x}")
PY
