"""Reproduce the unpublished M3 delta without changing the shared Git index."""
import os, subprocess as sp, sys, hashlib, zipfile, io, re, json
from pathlib import Path
root=Path(__file__).resolve().parent
cap=root.parent
repo=Path(sys.argv[1]).resolve(strict=True)
def git(*args,expected=0):
    proc=sp.run(["git","-c","core.autocrlf=false",*args],cwd=repo,stdout=sp.PIPE,check=False)
    if proc.returncode!=expected:raise RuntimeError((proc.returncode,args))
    return proc.stdout
head=git("rev-parse","HEAD").decode().strip()
assert head.startswith("79e6a3990")
untracked=git("ls-files","--others","--exclude-standard","--","aosp17").decode().splitlines()
assert set(untracked)==set(["aosp17/device/lenovo/tb371fc/rro/TB371FCFramework/res/xml/power_profile.xml"]+
 ["aosp17/kernel/unified/"+f for f in ["config.sha256","symvers.sha256","tb371fc_defconfig"]])
tracked=git("diff","--name-only","HEAD","--","aosp17").decode().splitlines()
assert len(tracked)==20
assert all(Path(name).suffix in ('.md','.te','.mk','.py','.sha256','.rules','.sh','') for name in tracked)
patch=git("diff","--full-index","HEAD","--","aosp17")
for name in untracked:patch+=git("diff","--no-index","--full-index","--","/dev/null",name,expected=1)
assert b'GIT binary patch' not in patch and patch.count(b'diff --git ')==24
patch.decode("utf8")
first=cap/"integration34/00-m3-source.patch"
assert first.read_bytes()==patch
series=[(first,""),(cap/"usb27/native-gadget.patch","aosp17/device/lenovo/tb371fc"),(cap/"pm28/touch-unified.patch","aosp17/kernel/unified"),
    (cap/"venus29/venus29.patch","aosp17"),(cap/"integration34/04-power-product.patch","aosp17/device/lenovo/tb371fc"),
    (cap/"wifi31/pno.patch","aosp17"),(cap/"peripherals33/hid.patch","aosp17"),(cap/"peripherals33/microsd-after-venus.patch","aosp17"),(cap/"modules35/native-loader.patch","aosp17")]
result={'base':head,'paths':55,'series':[]}
files=set()
for f,prefix in series:
    raw=f.read_bytes()
    result['series'].append(dict(file=f.relative_to(cap).as_posix(),directory=prefix,sha256=hashlib.sha256(raw).hexdigest()))
    for ln in raw.decode().splitlines():
        if ln.startswith('diff --git '):
            t=Path(prefix,ln.split(' ')[3].split('/',1)[1]).as_posix()
            if not t.startswith('aosp17/') or '..' in t.split('/'): raise RuntimeError(t)
            files.add(t)
with (root/'series.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
with (root/'base-files.zip').open('xb') as out:
    source=git("archive","--format=zip",head,"--","aosp17/device/lenovo/tb371fc","aosp17/kernel/config-audit","aosp17/kernel/unified","aosp17/kernel/cpustats","aosp17/vendor/lenovo/tb371fc/README.md")
    with zipfile.ZipFile(io.BytesIO(source)) as z, zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as small:
        names=set(z.namelist())
        for t in sorted(names&files):small.writestr(t,z.read(t))
print(head,len(files),'affected paths',len(series),'layers')
