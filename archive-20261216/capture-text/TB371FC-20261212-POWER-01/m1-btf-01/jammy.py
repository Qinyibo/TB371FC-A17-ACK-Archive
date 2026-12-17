#!/usr/bin/env python3
import hashlib, lzma, re, subprocess as sp
from pathlib import Path
mirror='https://mirrors.aliyun.com/ubuntu/'
suite='dists/jammy/'
def download(path, sha=None):
    target = Path(path.split('/')[-1])
    if not target.exists():
        sp.run(['curl','-fsSL','--max-time','90','-o',str(target)+'.part',mirror+path],check=True)
        Path(str(target)+'.part').rename(target)
    if sha and hashlib.file_digest(target.open('rb'),'sha256').hexdigest()!=sha:
        raise SystemExit(f'checksum mismatch: {path}')
    return target
rel=download(suite+'InRelease')
sp.run(['gpgv','--keyring','/usr/share/keyrings/ubuntu-archive-keyring.gpg',str(rel)],check=True)
for section in ('universe','main'):
    filename=section+'/binary-amd64/Packages.xz'
    h,=re.findall(r'^\s*([a-f0-9]{64})\s+\d+\s+'+re.escape(filename)+'$',rel.read_text(),re.M)
    dst=Path(section+'.xz')
    if not dst.exists():
        download(suite+filename,h).rename(dst)
    if hashlib.sha256(dst.read_bytes()).hexdigest()!=h:
        raise SystemExit('index hash failed')
    for entry in lzma.open(dst,'rt').read().split('\n\n'):
        if entry.partition('\n')[0] not in ('Package: pahole','Package: dwarves','Package: libbpf0'):
            continue
        fields=dict(l.split(': ',1) for l in entry.splitlines() if ': ' in l and not l.startswith(' '))
        print(*(fields.get(f) for f in ('Package','Version','Depends','Filename','SHA256')),flush=True)
        file=download(fields['Filename'],fields['SHA256'])
        sp.run(['dpkg-deb','-x',str(file),'tools'],check=True)
