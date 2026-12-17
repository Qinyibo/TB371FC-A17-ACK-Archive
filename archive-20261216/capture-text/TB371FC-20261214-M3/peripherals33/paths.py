from pathlib import Path
import json,re
m=Path("D:/TB371FC-6.18-工程归档/00-索引和脚本/manifest.jsonl")
files=set()
for line in m.open(encoding="utf8"):
    if not re.search(r'test-(0[5-9]\d|1[0-5]\d)',line):continue
    item=json.loads(line)
    p=Path(item["new"])
    if item["bytes"] < 18*1024**2 and p.suffix in ('.log','.txt') and re.search(r'kernel-kmsg|console-cdc|dmesg|mount|block|mmc|sysfs|bootlog|storage|serial|fast-',p.name):
        files.add(p)
print("Selected",len(files))
matches={}
for f in sorted(files):
    if not f.is_file():continue
    data=f.read_bytes()
    for path in re.findall(rb'/devices/platform/soc@0/8804000\.mmc/mmc_host/mmc\d+/mmc\d+:[a-fA-F0-9]+/block/mmcblk\d+',data):
        if path not in matches:matches[path]=f
    if len(matches)>=2:break
print("paths",len(matches))
for k,v in matches.items():print(k.decode(),v)
