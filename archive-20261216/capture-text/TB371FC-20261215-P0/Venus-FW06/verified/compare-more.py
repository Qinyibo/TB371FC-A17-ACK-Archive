from pathlib import Path
from collections import Counter,defaultdict
import os,sys,stat
def get(root):
 a={};inodes=defaultdict(set)
 for p in (root,*root.rglob('*')):
  s=p.lstat();n=str(p.relative_to(root))
  a[n]=(s.st_nlink,s.st_mtime_ns,s.st_size,s.st_rdev,s.st_blocks)
  if not stat.S_ISDIR(s.st_mode):inodes[s.st_ino].add(n)
 return a,{tuple(sorted(g)) for g in inodes.values() if len(g)>1}
l,g=get(Path('baseline'));r,h=get(Path('output'))
assert l.keys()==r.keys()
print('hardlink groups equal',g==h,'n',len(g),len(h))
for i,k in enumerate(['nlink','mtime_ns','size','rdev','blocks']):print(k,sum(l[x][i]!=r[x][i] for x in l))
print('time pairs',Counter((l[x][1],r[x][1]) for x in l).most_common(4))
