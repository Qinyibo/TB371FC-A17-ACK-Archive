from struct import unpack_from,unpack
from pathlib import Path
import sys
def dt(buf):
    magic,total,i,strings=unpack_from(">4I",buf)
    assert magic==0xd00dfeed and total<=len(buf)
    root={}
    stack=[]
    while i<total:
        tag,=unpack_from(">I",buf,i)
        i+=4
        if tag==1:
            end=buf.index(0,i)
            stack.append(buf[i:end].decode())
            i=(end+4)&~3
            root['/'.join(stack)]={}
        elif tag==2: stack.pop()
        elif tag==3:
            n,a=unpack_from('>II',buf,i);i+=8
            k=buf[strings+a:buf.index(0,strings+a)].decode()
            root['/'.join(stack)][k]=buf[i:i+n]
            i=(i+n+3)&~3
        elif tag==4:continue
        elif tag==9:break
        else:raise ValueError(tag)
    assert not stack
    return root

import subprocess as sp,hashlib
b=sp.check_output([sys.argv[1],'-s','TB371FC-UNIT-A','exec-out','cat /dev/block/by-name/dtbo_a'],timeout=20)
h=hashlib.sha256(b).hexdigest()
assert h=='c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372'
print('read only',h)
magic,size,hdr,step,n,start,page,ver=unpack_from('>8I',b)
assert magic==0xd7b7ab1e and ver==0 and hdr==32 and step==32 and size<=len(b)

from collections import defaultdict
rows=defaultdict(list)
for idx in range(n):
    length,off=unpack_from('>2I',b,start+idx*step)
    tree=dt(b[off:off+length])
    for node,data in tree.items():
        if 'spinel_tianma_nt36532' not in node:continue
        for key,blob in data.items():
            if not any(x in key for x in ('dfps','refresh','framerate','porch','pulse-width','panel-width','panel-height','clockrate','clk-rate','panel-clock','dynamic-clk','supported-bit','timing-switch')):continue
            if 'command' in key or len(blob)>100:continue
            if blob and blob[-1]==0 and all((32<=c<=126) or c==0 for c in blob):
                val=blob.rstrip(b'\0').decode().replace('\0',',')
            elif len(blob)%4==0:
                val=tuple(int.from_bytes(blob[j:j+4],'big') for j in range(0,len(blob),4))
            else:
                val=blob.hex()
            rows[(key,val)].append(idx)
for (key,v),indices in sorted(rows.items()):
    print(key,v,'entries',indices)
assert all(72 not in v for (k,v) in rows if 'dfps-list' in k)
