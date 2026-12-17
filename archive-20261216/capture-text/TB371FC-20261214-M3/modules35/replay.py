"""Replay only against an unused host directory and compare with the integrated source tree."""
from pathlib import Path
import zipfile,sys,subprocess,hashlib,json
root=Path(__file__).resolve().parent
target=Path(sys.argv[1]).resolve()
active=Path(sys.argv[2]).resolve(strict=True)
queue=json.loads((root/'series.json').read_text())
target.mkdir()
with zipfile.ZipFile(root/'base-files.zip') as z:
    for n in z.namelist():
        assert n.startswith('aosp17/') and '..' not in Path(n).parts
    z.extractall(target)
touched=set()
for index,item in enumerate(queue['series']):
    path=root.parent/item['file']
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==item['sha256']
    args=['git','apply','--no-index','-p1']
    if item['directory']:args.append('--directory='+item['directory'])
    subprocess.run([*args,'--check',path],cwd=target,check=True)
    subprocess.run([*args,path],cwd=target,check=True)
    print(index,item['file'],'OK')
    for line in raw.decode().splitlines():
        if line.startswith("diff --git "):
            touched.add(Path(item['directory'],line.split(' ')[3].split('/',1)[1]).relative_to('aosp17'))
assert len(touched)==queue["paths"]
for item in sorted(touched):
    src=active/item
    dest=target/'aosp17'/item
    if str(item)=='kernel/unified/compare-c208.py':
        assert not src.exists() and not dest.exists()
    else:
        assert src.read_bytes()==dest.read_bytes(),item
print('55 paths identical including 1 deletion')
