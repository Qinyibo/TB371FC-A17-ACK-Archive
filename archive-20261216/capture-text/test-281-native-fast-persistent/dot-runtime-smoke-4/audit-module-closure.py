from pathlib import Path
import re, json
w=Path("/var/tmp/tb371fc-222-fbe-quota.kgMWlt")
out=Path(__file__).resolve().parent
index={}
for p in w.rglob("*.ko"):
    n=p.stem.replace("-","_")
    index.setdefault(n,[]).append(p)
queue=["qcom_q6v5_pas","apr","snd_soc_sm8250"]
found={}
missing={}
def info(blob,key):
    pat=rb"(?:^|\0)"+key.encode()+rb"=([^\0]{0,1200})\0"
    m=re.search(pat,blob)
    return m[1].decode(errors="replace") if m else None
while queue:
    n=queue.pop(0)
    if n in found or n in missing: continue
    matches=index.get(n,[])
    if len(matches)!=1:
        missing[n]="absent" if not matches else "ambiguous"
        continue
    p=matches[0]
    blob=p.read_bytes()
    deps=info(blob,"depends")
    if deps is None:
        missing[n]="embedded dependency metadata absent"
        continue
    deps=[d.replace("-","_") for d in deps.split(",") if d]
    found[n]={"file":str(p.relative_to(w)),"vermagic":info(blob,"vermagic"),"depends":deps,"appended_signature_marker":blob.endswith(b"~Module signature appended~\n")}
    queue.extend(deps)
result={"cache_only":True,"expected_release":"6.18.65-tb371fc-android16-firststage","resolved":found,"unresolved":missing}
(out/"281-audio-module-closure.json").write_text(json.dumps(result,indent=2)+"\n")
print(f"{len(found)} resolved; {len(missing)} unresolved; releases: {sorted(set(str(x['vermagic']).split()[0] for x in found.values()))}; signatures with marker: {sum(x['appended_signature_marker'] for x in found.values())}")
if missing:
    print(missing)
