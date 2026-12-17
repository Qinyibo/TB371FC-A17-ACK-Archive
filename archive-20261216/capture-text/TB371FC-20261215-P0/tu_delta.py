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
old,new=map(Path,sys.argv[1:])
left,right=inventory(old),inventory(new)
key='lib64/hw/vulkan.freedreno.so'
diff=[p for p in sorted(left.keys()|right.keys()) if left.get(p)!=right.get(p)]
print('entries',len(left),len(right),'delta',diff[:10],len(diff))
if diff!=[key] or left[key][:-1]!=right[key][:-1]: raise ValueError('unexpected change')
def dyn(path):
    with path.open('rb') as f:
        ef=ELFFile(f)
        assert ef.elfclass==64 and ef['e_machine']=='EM_AARCH64'
        assert min(h['p_align'] for h in ef.iter_segments() if h['p_type']=='PT_LOAD')>=16384
        tags=list(ef.get_section_by_name('.dynamic').iter_tags())
        assert not any(t.entry.d_tag in ('DT_RPATH','DT_RUNPATH') for t in tags)
        sym=list(ef.get_section_by_name('.dynsym').iter_symbols())
        assert any(x.name=='HMI' and x['st_shndx']!='SHN_UNDEF' for x in sym)
        return sorted(t.needed for t in tags if t.entry.d_tag=='DT_NEEDED'),set(x.name for x in sym if x['st_shndx']=='SHN_UNDEF')
a,b=dyn(old/key),dyn(new/key)
if a[0]!=b[0] or b[1]-a[1]:raise ValueError((a[0],b[0],b[1]-a[1]))
print('needed',len(b[0]),'new undefined',len(b[1]-a[1]),'changed library sha',right[key][-1])
