from pathlib import Path
from hashlib import sha256
from collections import Counter
import os, stat
def digest(s):return sha256(s).hexdigest()
def require(test,what):
    if not test:raise ValueError(what)
def scan(root):
    result={}
    for item in [root,*root.rglob('*')]:
        s=item.lstat()
        label=os.getxattr(item,'security.selinux',follow_symlinks=False).rstrip(b'\0').decode()
        require(label.startswith('u:object_r:') and ':unlabeled:' not in label,(item,label))
        value=None
        if stat.S_ISREG(s.st_mode):value=digest(item.read_bytes())
        if stat.S_ISLNK(s.st_mode):value=os.readlink(item)
        attrs=tuple((k,os.getxattr(item,k,follow_symlinks=False)) for k in sorted(os.listxattr(item,follow_symlinks=False)) if k!='security.selinux')
        result[str(item.relative_to(root))]=(s.st_mode,s.st_uid,s.st_gid,s.st_rdev,attrs,label,value)
    return result
def delta(a,b):
    added=b.keys()-a.keys()
    removed=a.keys()-b.keys()
    require(not (added or removed),('inventory',added,removed))
    changed={}
    for path in a:
        fields=tuple(k for k,x,y in zip(('mode','uid','gid','rdev','attrs','context','content'),a[path],b[path]) if x!=y)
        if fields:changed[path]=fields
    return changed
a,b,c=map(scan,map(Path,['base','wireless','next']))
print('EROFS inventories',len(a),len(b),len(c),'0 unlabeled')
one,two=delta(a,b),delta(b,c)
expected={f'etc/selinux/{f}':('content',) for f in ['vendor_file_contexts','vendor_sepolicy.cil']}
for name in ('amss.bin','board-2.bin','m3.bin'):
    key=f'firmware/ath11k/QCA6390/hw2.0/{name}'
    expected[key]=('context',)
    require(a[key][-2]=='u:object_r:vendor_firmware_file:s0',key)
    require(b[key][-2]=='u:object_r:vendor_tb_ath11k_firmware:s0',key)
require(one==expected,('unrelated change',one))
modules=(Path(os.environ['up'])/'vendor.list').read_text().splitlines()
require(len(modules)==14 and two=={'lib/modules/'+m:('content',) for m in modules},two)
print('step1',one)
print('step2',two)
