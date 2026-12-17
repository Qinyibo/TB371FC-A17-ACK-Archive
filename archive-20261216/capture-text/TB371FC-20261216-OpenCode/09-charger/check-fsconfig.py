import os, stat
from pathlib import Path
src = Path('/mnt/aosp17/tb371fc-p0-clock-1215/night-1216-0237/pno/pno02')
fs = []
for line in (src/'fsconfig').read_text().splitlines():
    p,u,g,m = line.split()
    fs.append(p)
print('fsconfig lines', len(fs), 'unique', len(set(fs)))
root = src
tree = {'vendor'}
for p in (root/'vendor').rglob('*'):
    tree.add(str(p.relative_to(root)).replace('\\','/'))
print('tree paths', len(tree))
print('in fsconfig not tree', sorted(set(fs)-tree)[:20])
print('in tree not fsconfig', sorted(tree-set(fs))[:20])
dup = [x for x in set(fs) if fs.count(x)>1]
print('dups', dup)
