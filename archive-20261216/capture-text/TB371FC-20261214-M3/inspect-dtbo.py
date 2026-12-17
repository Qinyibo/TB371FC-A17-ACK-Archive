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
seen={}
for i in range(n):
    l,o=unpack_from('>2I',b,start+i*step)
    tree=dt(b[o:o+l])
    for path,props in tree.items():
        if b'ps5169' in props.get('compatible',b'').lower() or 'redriver@28' in path:
            if path.startswith('/__'):continue
            key=tuple((k,v) for k,v in props.items() if k!='phandle')
            seen.setdefault(key,[]).append((i,path))
print('DTBO count',n,'groups',len(seen))
for key,paths in seen.items():
    print('entries',[i for i,p in paths],paths[0][1])
    print(*[(k,v.hex() if not v.endswith(b'\0') else repr(v)) for k,v in key],sep='\n')
