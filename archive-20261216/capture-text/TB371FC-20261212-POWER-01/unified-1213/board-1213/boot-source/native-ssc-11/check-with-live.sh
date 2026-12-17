set -euo pipefail
src=$1
vendor=$2
dst=$3
host=$4
cfg=$5
check=$6
mkdir "$dst" "$dst/apex" "$dst/vendor" "$dst/vendor/etc"
cp -a "$src"/{system,system_ext,product,odm} "$dst/"
cp -a "$vendor/etc/vintf" "$dst/vendor/etc/"
"$host/bin/apexd_host" --tool_path "$host" --vendor_path "$vendor" --apex_path "$dst/apex"
python3 - "$src/apex" "$dst/apex" "$vendor" <<'PY'
import shutil, sys
from pathlib import Path
from xml.etree import ElementTree as ET
live, staged, vendor = map(Path,sys.argv[1:])
def table(path):
    return ET.parse(path/'apex-info-list.xml').getroot()
result=table(live)
for entry in list(result):
    if entry.attrib['preinstalledModulePath'].startswith('/vendor/'):
        result.remove(entry)
    elif (live/entry.attrib['moduleName']).is_dir():
        name=entry.attrib['moduleName']
        shutil.copytree(live/name,staged/name)
actual=table(staged)
files={f'/vendor/apex/{f.name}' for f in (vendor/'apex').iterdir() if f.suffix in {'.capex','.apex'}}
if not files or {e.attrib['preinstalledModulePath'] for e in actual}!=files:
    sys.exit('Vendor APEX collection mismatch')
for entry in actual:
    name=entry.attrib['moduleName']
    if any(e.attrib['moduleName']==name for e in result):
        sys.exit(f'Duplicate APEX: {name}')
    print('Vendor APEX',name,entry.attrib['versionCode'])
    result.append(entry)
ET.ElementTree(result).write(staged/'apex-info-list.xml',encoding='utf-8',xml_declaration=True)
PY
AOSP_HOST_BIN="$host/bin" bash "$check" "$dst" "$cfg"
