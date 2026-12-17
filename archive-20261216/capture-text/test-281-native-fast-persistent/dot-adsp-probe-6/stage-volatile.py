from pathlib import Path
import hashlib, json, shutil
d=Path(__file__).resolve().parent
source=Path('/mnt/c/Users/<HOSTUSER>/Documents/Codex/2026-11-28/new-chat-4/work/TB371FC-ack156-qualification/private-blobs/firmware/qcom/sm8250')
rows=json.loads((d/'pas-abi.json').read_text())
assert len(rows)==7 and rows[-1]['module']=='qcom_q6v5_pas' and not any(r['wrong'] for r in rows)
stage=d/'payload'; stage.mkdir(exist_ok=False)
for r in rows:
    q=Path(r['path']).resolve()
    assert q.is_relative_to('/var/tmp/tb371fc-222-fbe-quota.kgMWlt') and q.name==r['file']
    assert hashlib.sha256(q.read_bytes()).hexdigest()==r['sha256']
    shutil.copyfile(q,stage/q.name)
manifest=[]
for line in (d.parent/'dot-runtime-smoke-4/adsp-vendor-files.sha256').read_text().splitlines():
    h,n=line.split()
    f=source/Path(n).name
    assert f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest()==h
    shutil.copyfile(f,stage/f.name)
    manifest.append(h+'  '+f.name)
assert len(manifest)==20 and len(list(stage.iterdir()))==27
(d/'firmware.sha256').write_text('\n'.join(manifest)+'\n')
print('Staged 7 ABI-verified modules and 20 stock firmware files for volatile probe only')
