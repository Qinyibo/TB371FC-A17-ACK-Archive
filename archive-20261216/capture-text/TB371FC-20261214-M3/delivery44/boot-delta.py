"""Compare two complete v2 payloads in memory against their actual module deliveries."""
import os,gzip,csv,struct,hashlib,zlib
from pathlib import Path
def require(test,what):
    if not test: raise ValueError(what)
def sha(b):return hashlib.sha256(b).hexdigest()
def readboot(path,config_path):
    raw=Path(path).read_bytes()
    k,_,r,_,s,_,_,page,v=struct.unpack_from('<9I',raw,8)
    require(raw[:8]==b'ANDROID!' and v==2 and page==4096 and not s,'layout')
    dt=struct.unpack_from('<I',raw,1648)[0]
    idx=page
    def field(size):
        nonlocal idx
        end=idx+size
        value=raw[idx:end]
        idx=(end+page-1)//page*page
        require(len(value)==size and not any(raw[end:idx]),'v2 padding')
        return value
    kernel,init,tree=field(k),field(r),field(dt)
    require(idx==len(raw),'unexpected extra payload')
    image=gzip.decompress(kernel)
    marker=b'IKCFG_ST'+bytes.fromhex('1f8b08')
    require(image.count(marker)==1,'expected one embedded config')
    cfg=zlib.decompress(image[image.index(marker)+8:],31)
    require(cfg==config_path.read_bytes(),('embedded .config',path))
    print('embedded .config',sha(cfg))
    data=gzip.decompress(init)
    idx=0
    entries={}
    while True:
        h=data[idx:idx+110]
        require(h[:6]==b'070701','not newc')
        size=int(h[54:62],16)
        length=int(h[94:102],16)
        idx+=110
        name=data[idx:idx+length-1].decode()
        require(data[idx+length-1]==0 and name not in entries,name)
        idx=(idx+length+3)&~3
        entries[name]=(h[:54]+h[62:],sha(data[idx:idx+size]))
        idx=(idx+size+3)&~3
        if name=='TRAILER!!!':break
    require(not any(data[idx:]),'cpio extra payload')
    hdr=raw[:8]+raw[12:16]+raw[20:576]+raw[596:page]
    return hdr,tree,entries,sha(kernel)
def manifest(path):
    with path.open() as f:rows=list(csv.DictReader(f,delimiter='\t'))
    require(len({row['name'] for row in rows})==len(rows)==114,'manifest')
    return rows
def pair(archive,vendor,gate):
    modules={}
    for path,(_,value) in archive.items():
        if path.endswith('.ko'):modules[('boot',path)]=value
    for file in Path(vendor).rglob('*.ko'):
        modules[('vendor',str(file.relative_to(vendor)))]=sha(file.read_bytes())
    want={(row['origin'],'lib/modules/'+row['filename']):row['sha256'] for row in gate}
    diff=sorted(k for k in modules.keys()|want.keys() if modules.get(k)!=want.get(k))
    return diff
if __name__=='__main__':
    boot=readboot(os.environ['b20'],Path(os.environ['ud'])/'base01/out/.config')
    trial=readboot(os.environ['b23'],Path(os.environ['ko'])/'.config')
    require(boot[:2]==trial[:2],'changed header fields or DTB')
    print('v2 header same except sizes and image ID. DTB',sha(boot[1]))
    before,after=boot[2],trial[2]
    require(list(before)==list(after),'cpio inventory/order')
    changes=[]
    for path in before:
        require(before[path][0]==after[path][0],('metadata',path))
        if before[path][1]!=after[path][1]:changes.append(path)
    require(len(changes)==100 and all(p.startswith('lib/modules/') and p.endswith('.ko') for p in changes),changes)
    print(len(before)-1,'newc entries, 100 ko changed, no other file changes. Kernels',boot[3],trial[3])
    old=manifest(Path(os.environ['n'])/'wlan24-gate/modules.tsv')
    new=manifest(Path(os.environ['job'])/'release/gate/modules.tsv')
    for b,v,g,name,count in [(before,'base',old,'20+21',0),(before,'wireless',old,'20+WLAN24',0),(after,'next',new,'23+23',0),(before,'next',old,'20+23',14),(after,'wireless',new,'23+WLAN24',14),(after,'base',new,'23+21',14)]:
        mismatches=pair(b,v,g)
        require(len(mismatches)==count and all(k[0]=='vendor' for k in mismatches),(name,mismatches))
        print(name,'REJECT' if mismatches else 'MATCH',len(mismatches),'mismatched modules')
