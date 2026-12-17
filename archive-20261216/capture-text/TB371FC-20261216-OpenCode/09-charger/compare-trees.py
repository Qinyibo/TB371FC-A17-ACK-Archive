import os, stat, hashlib, sys
from pathlib import Path

def inventory(root):
    out = {}
    for p in (root, *root.rglob('*')):
        s = p.lstat()
        rel = str(p.relative_to(root))
        x = os.getxattr(p, 'security.selinux', follow_symlinks=False)
        if stat.S_ISREG(s.st_mode):
            data = hashlib.sha256(p.read_bytes()).hexdigest()
        elif stat.S_ISLNK(s.st_mode):
            data = '->' + os.readlink(p)
        else:
            data = None
        out[rel] = (s.st_mode, s.st_uid, s.st_gid, x, data)
    return out

a = inventory(Path(sys.argv[1]))
b = inventory(Path(sys.argv[2]))
print('A', len(a), 'B', len(b))
print('missing', sorted(set(a)-set(b))[:20])
print('extra', sorted(set(b)-set(a))[:20])
for k in sorted(set(a)&set(b)):
    if a[k] != b[k]:
        if a[k][4] != b[k][4] and not (isinstance(a[k][4], str) and a[k][4].startswith('->')):
            print('DIFF-CONTENT', k, a[k][4][:16], b[k][4][:16])
        else:
            print('DIFF', k, a[k][:4], b[k][:4], a[k][4], b[k][4])
