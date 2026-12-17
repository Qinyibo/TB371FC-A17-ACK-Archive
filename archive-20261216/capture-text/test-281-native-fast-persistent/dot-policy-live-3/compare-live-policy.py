from pathlib import Path
import hashlib, json, sys, tarfile

run=Path(__file__).resolve().parent
ref=run.parent.parent / "test-258-ufs-bundle-autostart" / "policy-input"
allowed={"system/etc/selinux/"+k for k in ("plat_sepolicy.cil","mapping/30.0.cil","mapping/30.0.compat.cil","plat_sepolicy_and_mapping.sha256")}
for part in ("system_ext","product"):
    allowed.update(part+"/etc/selinux/"+k for k in (part+"_sepolicy.cil","mapping/30.0.cil","mapping/30.0.compat.cil",part+"_sepolicy_and_mapping.sha256"))
allowed.update("vendor/etc/selinux/"+k for k in ("plat_pub_versioned.cil","vendor_sepolicy.cil","plat_sepolicy_vers.txt","precompiled_sepolicy","precompiled_sepolicy.plat_sepolicy_and_mapping.sha256","precompiled_sepolicy.system_ext_sepolicy_and_mapping.sha256","precompiled_sepolicy.product_sepolicy_and_mapping.sha256"))
allowed.update(("odm/etc/selinux/precompiled_sepolicy","sys/fs/selinux/policy"))
items={}
skipped={}
def sha(buf):
    return hashlib.sha256(buf).hexdigest()
with tarfile.open(run/"live-selinux-inputs.tar","r:") as src:
    for h in src:
        name=h.name.removeprefix("./")
        if name not in allowed or name in items or name in skipped:
            raise ValueError(f"Unexpected or duplicate archive item: {name}")
        if not h.isreg():
            skipped[name]="not a regular file"
            continue
        if not 0 <= h.size <= 16*1024*1024:
            raise ValueError(f"Unexpected archive entry length: {name}")
        items[name]=src.extractfile(h).read()
manifest={}
for name, data in items.items():
    part, *_, suffix=name.split("/")
    rest=name.split("/etc/selinux/",1)
    other=ref/part/rest[1] if len(rest)>1 else None
    archived=other.read_bytes() if other is not None and other.is_file() else None
    manifest[name]={"bytes":len(data),"sha256":sha(data),"matches_258":data==archived if archived is not None else None}
compat={}
for part, prefix in (("system","plat"),("system_ext","system_ext"),("product","product")):
    f=prefix+"_sepolicy_and_mapping.sha256"
    a=items.get(part+"/etc/selinux/"+f)
    b=items.get("vendor/etc/selinux/precompiled_sepolicy."+f)
    compat[part]={"system_side_present":bool(a),"vendor_side_present":bool(b),"matches":a.strip()==b.strip() if a and b else None}
compiled=items.get("vendor/etc/selinux/precompiled_sepolicy")
live=items.get("sys/fs/selinux/policy")
minimal={"files":manifest,"skipped":skipped,"snapshot_missing":sorted(allowed-items.keys()-skipped.keys()),"precompiled_marker_matches":compat,"kernel_bytes_match_vendor_blob":live==compiled if live and compiled else None}
(run/"live-policy-compare.json").write_text(json.dumps(minimal,indent=2)+"\n",encoding="utf8")
print(json.dumps({"count":len(items),"matches_258":sum(i["matches_258"] is True for i in manifest.values()),"differs_258":[n for n,i in manifest.items() if i["matches_258"] is False],"compat":compat,"live_binary_bytes":len(live or b""),"kernel_bytes_match_vendor_blob":minimal["kernel_bytes_match_vendor_blob"]},indent=2))
