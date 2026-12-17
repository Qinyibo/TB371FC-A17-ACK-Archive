from pathlib import Path
from elftools.elf.elffile import ELFFile
import os, stat, hashlib, sys, collections
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def inventory(root):
    files={}
    for p in (root,*root.rglob('*')):
        s=p.lstat()
        ctx=os.getxattr(p,'security.selinux',follow_symlinks=False).rstrip(b'\0')
        if b'unlabeled' in ctx or not ctx: raise ValueError(p)
        attrs={k:os.getxattr(p,k,follow_symlinks=False) for k in os.listxattr(p,follow_symlinks=False)}
        data=digest(p) if stat.S_ISREG(s.st_mode) else os.readlink(p) if stat.S_ISLNK(s.st_mode) else None
        files[str(p.relative_to(root))]=(s.st_mode,s.st_uid,s.st_gid,attrs,data)
    return files
old,new,source=map(Path,sys.argv[1:])
left,right=inventory(old),inventory(new)
hw='etc/init/hw/init.tb371fc.rc'
dup='etc/init/init.tb371fc.rc'
diff=[p for p in sorted(left.keys()|right.keys()) if left.get(p)!=right.get(p)]
print('entries',len(left),len(right),'delta',diff[:10],len(diff))
if set(diff)!={hw,dup} or dup in right or left[hw][:-1]!=right[hw][:-1] or digest(source)!=right[hw][-1] or left[dup][-1]!=right[hw][-1]:
    raise ValueError('Unexpected delta')
stats=collections.Counter()
with open('rc01/host-elf.tsv','x') as out:
    for k,data in sorted(right.items()):
        if not stat.S_ISREG(data[0]): continue
        with (new/k).open('rb') as f:
            if f.read(4)!=b'\x7fELF': continue
            f.seek(0)
            ef=ELFFile(f)
            if k.startswith('firmware/') and ef['e_type']=='ET_EXEC':
                stats['firmware']+=1
                continue
            if k=='lib/rfsa/adsp/libsns_low_lat_stream_skel.so' and ef['e_machine']=='EM_QDSP6':
                stats['adsp']+=1
                continue
            if k=='etc/bpf/filterPowerSupplyEvents.o':
                if (ef['e_machine'],ef.elfclass,ef['e_type'])!=('EM_BPF',64,'ET_REL'):raise ValueError(k)
                stats['bpf']+=1
                continue
            if ef['e_machine']!='EM_AARCH64' or ef.elfclass!=64: raise ValueError(k)
            if ef['e_type']=='ET_REL':
                stats['module']+=1
                continue
            loads=[s for s in ef.iter_segments() if s['p_type']=='PT_LOAD']
            align=min(s['p_align'] for s in loads)
            if any((s['p_offset']-s['p_vaddr'])%s['p_align'] for s in loads): raise ValueError(k)
            stats[align]+=1
            print(k,align,data[-1],sep='\t',file=out)
print('labels valid, unchanged ELFs',dict(stats))
