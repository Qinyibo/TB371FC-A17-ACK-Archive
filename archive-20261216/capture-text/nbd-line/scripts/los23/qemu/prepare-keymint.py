from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
sdk = 'sdk36-reference/vendor-fs.img'
img = 'system-keymint.raw'
folder = Path('sdk36-reference/keymint-files')
folder.mkdir(exist_ok=True)
basedir = '/system/etc/tb371fc-qemu'

def dbg(image, command):
    return subprocess.check_output(['debugfs', '-R', command, image], stderr=subprocess.DEVNULL, text=True)

def dump(path, destination):
    dbg(sdk, f'dump {path} {destination}')
    return destination.is_file()

def label(name):
    out = folder / (name + '.label')
    out.write_bytes(f'u:object_r:{name}:s0\0'.encode())
    return out

commands = [f'mkdir {basedir}', f'ea_set {basedir} security.selinux -f {label("system_file")}',
            f'mkdir {basedir}/lib64', f'ea_set {basedir}/lib64 security.selinux -f {label("system_file")}']
main = folder / 'keymint-service'
assert dump('/bin/hw/android.hardware.security.keymint-service',main)
commands += [f'write {main} {basedir}/keymint-service',
             f'set_inode_field {basedir}/keymint-service mode 0100755',
             f'ea_set {basedir}/keymint-service security.selinux -f {label("hal_keymaster_default_exec")}']
need = lambda f: re.findall(r'\(NEEDED\).*?\[(.*?)\]', subprocess.check_output(['readelf','-d',f],text=True))
system_libs = dict.fromkeys(('libc.so','libm.so','libdl.so','liblog.so','libbase.so','libc++.so','libbinder_ndk.so','libcrypto.so','libutils.so','libcutils.so'))
pending = need(main)
seen = set(system_libs)
while pending:
    name = pending.pop()
    if name in seen:
        continue
    seen.add(name)
    local = folder / name
    if not dump(f'/lib64/{name}', local):
        print('SDK vendor lacks', name)
        continue
    commands += [f'write {local} {basedir}/lib64/{name}',
                 f'ea_set {basedir}/lib64/{name} security.selinux -f {label("system_file")}']
    pending.extend(need(local))
manifest = ET.parse('../android16-firststage-device01-73193d6/vendor-b-audit/vendor-b-manifest.xml')
for name in ('keymint','secureclock','sharedsecret'):
    xml = dbg(sdk, f'cat /etc/vintf/manifest/android.hardware.security.{name}-service.xml')
    for hal in ET.fromstring(xml).findall('hal'):
        manifest.getroot().append(hal)
file = folder / 'manifest.xml'
manifest.write(file, encoding='utf-8')
commands += [f'write {file} {basedir}/manifest.xml',
             f'ea_set {basedir}/manifest.xml security.selinux -f {label("vendor_configs_file")}']
Path('edit-keymint.debugfs').write_text('\n'.join(commands)+'\n')
