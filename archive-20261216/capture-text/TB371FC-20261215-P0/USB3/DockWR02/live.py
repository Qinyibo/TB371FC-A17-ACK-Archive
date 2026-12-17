import sys
sys.path.insert(0,'../..')
from slot import *
s=sys.argv[1]
if s not in {'fw06','dr01','role','dp','ug03','dp03'}:raise ValueError(s)
artifact=sys.argv[2] if len(sys.argv)==3 else s
if not artifact.isalnum():raise ValueError(artifact)
for ext in ['-ids.tsv','-vintf.tar']:
 if Path(artifact+ext).exists():raise FileExistsError(artifact+ext)
v='c606d80f713a9e5839a9763efaaab1f079d7f8175720f20e8cdf330e49b4bb49' if s=='fw06' else 'ff9e8b0f9f4016729600113a949c7590a8cab59173318d091c0e3d955f6c2aa7'
if s in ('ug03','dp03'):
 v='d8b821a89d207043d572ce6943aaade25011010ef492033bfd29394e07878b0f'
 got=root('sha256sum /vendor/bin/hw/android.hardware.usb.gadget-service.tb371fc').split()[0]
 check(got=='e5017df0f5a2ab12729435fc27b3bda38a28db07af0412be679653b6fd2ba935','gadget')
 print('Gadget',got)
stage={'ug03':'role','dp03':'dp'}.get(s,s)
n,h={'role':(31649792,'6513030041cc613db842b42b0f7685942fe7d475da7f01ec75501e5355e2eeac'),'dp':(31657984,'ab22a4b20df7cc7a462092ad1e68d57143e01b9769ddebd7467ba0dd8988ef5a')}.get(stage,(31649792,'35ca16aed81b68a85f05187cad5a6e361c0f6e399719e8f0ff26e97129158c44'))
for path,size,want in [('/dev/block/mapper/vendor_a',110526464 if s in ('ug03','dp03') else 110522368,v),('/dev/block/by-name/boot_a',n,h)]:
 got=root(f'head -c {size} {path} | sha256sum').split()[0]
 print(path,got)
 check(got==want,'readback')
check(sh('getprop sys.boot_completed')=='1','boot')
check(sh('getprop init.svc.bootanim')=='stopped','bootanim')
files='/vendor/firmware/qcom/tb371fc/venus.*'
pins=dict((l.split()[1],l.split()[0]) for l in Path('venus.sha256').read_text().splitlines())
got=dict((l.split()[1],l.split()[0]) for l in root('sha256sum '+files).splitlines())
check(got==pins and len(got)==11,'firmware mismatch')
check(root('ls -Z '+files).count('u:object_r:vendor_firmware_file:s0')==11,'firmware labels')
print("11/11 Venus hashes + labels")
errors=root('dmesg | awk \'tolower($0) ~ /venus.*(fail|fatal|error|-2)/ {n++}END{print n+0}\'')
print('venus error markers',errors)
check(errors=='0','venus messages require review')
info=root('cat /sys/class/video4linux/video{0,1}/name;cat /sys/class/net/wlan0/operstate;ls /sys/class/bluetooth;cat /sys/module/tb371fc_smb1396_pps/parameters/enable;cat /sys/class/udc/a600000.usb/state;cat /sys/class/typec/port0/{power_role,data_role}; dumpsys sensorservice | grep "Total 41 h/w"; service check android.hardware.usb.IUsb/default;grep "00-0[02]:" /proc/asound/pcm')
print(info)
for key in ['qcom-venus-decoder','qcom-venus-encoder','hci0','N','configured','[sink]','up','00-00:','00-02:', 'default: found','41 h/w']:check(key in info,key)
check(('[device]' if s in ('fw06','dr01') else 'host [device]') in info.splitlines(),'role')
HAL='android.hardware.usb-service.tb371fc'
u=root('sha256sum /vendor/bin/hw/'+HAL).split()[0]
print('USB port HAL',u)
check(u==('9a98dca84a5ab34fd528895228e55cca6f7d24d65e6ddad7714a52a409487519' if s=='fw06' else '9f51da5dc36a653b4ab774df2747038a9ad51ce5cbdae1d5b6d3f173477114d6'),'HAL')
print(root('pidof '+HAL+'; dumpsys usb |grep -E "current_(data_role|power_role|mode)="'))
data=root('for f in /sys/module/*/notes/.note.gnu.build-id; do printf "%s " "$f"; od -An -tx1 -v -j16 "$f" | tr -d "[:space:]";echo;done')
ids={l.split()[0].split('/')[3]:l.split()[1] for l in data.splitlines()}
prev=dict(l.split() for l in Path('../../WiFi-Recovery01/wr01live.tsv').read_text().splitlines())
print('loaded',len(ids),'mismatches',sorted(k for k in prev if ids.get(k)!=prev[k]))
if stage=='dp':
 import csv
 with open('proof/dp/modules.tsv') as f:
  board={r['name']:r['build_id'] for r in csv.DictReader(f,delimiter='\t')}
 check(len(board)==121 and all(board[k]==v for k,v in prev.items()),'DP manifest')
 prev=board
check(ids==prev,'module identity')
Path(artifact+'-ids.tsv').write_text(''.join(k+'\t'+v+'\n' for k,v in sorted(ids.items())))
tar=sp.check_output(adb+['exec-out','su 0 sh -c '+shlex.quote('cd / && tar -cf - system/etc/vintf vendor/etc/vintf system_ext/etc/vintf apex/apex-info-list.xml apex/*/etc/vintf')],timeout=12)
Path(artifact+'-vintf.tar').write_bytes(tar)
print(s,'RUN_OK')
