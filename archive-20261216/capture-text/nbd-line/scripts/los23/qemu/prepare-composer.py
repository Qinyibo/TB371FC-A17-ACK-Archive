import re
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

sdk='sdk36-reference/vendor-fs.img'
image='system-composer-013.raw'
folder=Path('sdk36-reference/composer-files')
folder.mkdir(exist_ok=True)
base='/system/etc/tb371fc-qemu'
binary='android.hardware.graphics.composer3-service.ranchu'
allocator='android.hardware.graphics.allocator-service.ranchu'

def debug(command):
    return subprocess.check_output(['debugfs','-R',command,sdk],stderr=subprocess.DEVNULL,text=True)

def collect(source, name):
    dest=folder/name
    debug(f'dump {source} {dest}')
    return dest if dest.is_file() else None

def libs(path):
    return re.findall(r'\(NEEDED\).*?\[(.*?)\]',subprocess.check_output(['readelf','-d',path],text=True))

def label(name):
    path=folder/(name+'.label')
    path.write_bytes(f'u:object_r:{name}:s0\0'.encode())
    return path

common=label('system_file')
lines=[]
pending=[]
for name, tag in [(binary,'hal_graphics_composer_default_exec'),(allocator,'hal_graphics_allocator_default_exec')]:
    path=collect('/bin/hw/'+name,name)
    assert path
    lines += [f'write {path} {base}/{name}',f'set_inode_field {base}/{name} mode 0100755',f'ea_set {base}/{name} security.selinux -f {label(tag)}']
    pending.extend(libs(path))
seen=set('libc.so libm.so libdl.so liblog.so libbase.so libc++.so libbinder_ndk.so libcrypto.so libutils.so libcutils.so libui.so libsync.so libhidlbase.so'.split())
while pending:
    name=pending.pop()
    if name in seen:
        continue
    seen.add(name)
    path=collect('/lib64/'+name,name)
    if not path:
        print('Missing SDK vendor lib:', name)
        continue
    lines += [f'write {path} {base}/lib64/{name}',f'ea_set {base}/lib64/{name} security.selinux -f {common}']
    pending.extend(libs(path))
manifest=ET.parse('manifest-010.xml')
root=manifest.getroot()
for hal in root.findall('hal'):
    if hal.findtext('name') in {'android.hardware.graphics.composer','android.hardware.graphics.allocator'}:
        root.remove(hal)
for name in ('hwc3.xml','android.hardware.graphics.gralloc.ranchu.xml'):
    for hal in ET.fromstring(debug(f'cat /etc/vintf/manifest/{name}')).findall('hal'):
        root.append(hal)
manifest.write('manifest-013.xml',encoding='utf-8')
lines += [f'rm {base}/manifest.xml',f'write manifest-013.xml {base}/manifest.xml',
          f'ea_set {base}/manifest.xml security.selinux -f {label("vendor_configs_file")}']
Path('edit-013.debugfs').write_text('\n'.join(lines)+'\n')
