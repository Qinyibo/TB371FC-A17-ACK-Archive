#!/usr/bin/env python3
# Offline only: native pin-ownership correction plus inactive stock codec map.
import hashlib,json,runpy,struct,subprocess as S,tempfile
from pathlib import Path
B=Path('/mnt/d/capture/test-281-native-fast-persistent')
W=B/'dot-adsp-r2-early-pas'
BASE=W/'boot-r2-adsp-dummy-tdm-fe-v2-OFFLINE.img'
OUT=W/'boot-r2-adsp-speaker-pins-v2-OFFLINE.img'
DTBO=Path('/mnt/d/capture/TB371FC-281-FULL-USB-R2/dtbo-a.img')
sha=lambda b:hashlib.sha256(b).hexdigest()
pack=runpy.run_path(str(B/'dot-github-handoff/usb-r1/pack_usb_r1.py'))
import sys
sys.path.insert(0,str(W/'audio-reference'))
from audit_r2_audio_closure import table
def run(*a):return S.check_output([str(x) for x in a],text=True).strip()
def props(f,n):return run('fdtget','-p',f,n).splitlines()
def get(f,n,p,t='s'):return run('fdtget','-t',t,f,n,p)
def put(f,n,p,t,*v):return run('fdtput','-t',t,f,n,p,*v)
def lines(f):return run('dtc','-q','-s','-I','dtb','-O','dts',f).splitlines()
I='/soc@0/geniqup@8c0000/i2c@884000'
U='/soc@0/geniqup@9c0000/serial@988000'
T='/soc@0/pinctrl@f100000'
mapping={0x34:115,0x35:117,0x36:118,0x37:116}
raw=BASE.read_bytes()
assert sha(raw)=='edf47aca57d102c20ed76cd8b8edb84cca33049429d3452d03969f6b750eb814'
ov=DTBO.read_bytes()
assert sha(ov)=='c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372'
h,k,r,dt=pack['split'](raw)
with tempfile.TemporaryDirectory() as td:
 t=Path(td); a=t/'base.dtb'; b=t/'board.dtb'; m=t/'merged.dtb'; o=t/'entry2.dtbo'
 a.write_bytes(dt);b.write_bytes(dt)
 e=list(table(ov))[2];assert e[0]['index']==2;o.write_bytes(e[1])
 try: assert get(a,U,'compatible')=='qcom,geni-debug-uart'
 except S.CalledProcessError:
  import re
  parts=[l.strip().split(' ')[0] for l in lines(a) if 'geniqup@' in l]
  found=[]
  for p in parts:
   n='/soc@0/'+p+'/serial@988000'
   try:
    if get(a,n,'compatible')=='qcom,geni-debug-uart':found.append(n)
   except S.CalledProcessError:pass
  assert len(found)==1,found;U=found[0]
 assert get(a,U,'status')=='okay'
 assert get(a,I,'status')=='disabled' and get(a,I,'compatible')=='qcom,geni-i2c'
 assert run('fdtget','-l',a,I)==''
 assert get(a,T,'compatible')=='qcom,sm8250-pinctrl'
 pin=get(a,T,'phandle','x')
 pinset=T+'/qup-uart2-default-state'
 assert get(a,U,'pinctrl-0','x')==get(a,pinset,'phandle','x')
 assert get(a,pinset,'pins')=='gpio117 gpio118'
 put(b,U,'status','s','disabled');put(b,I,'status','s','okay')
 for addr,g in mapping.items():
  n=I+f'/tfa98xx@{addr:x}'
  run('fdtput','-c',b,n)
  put(b,n,'compatible','s','nxp,tfa9894','tfa,tfa98xx')
  put(b,n,'status','s','disabled')
  put(b,n,'#sound-dai-cells','x','1')
  put(b,n,'sound-name-prefix','s',{0x34:'Primary Left',0x35:'Primary Right',0x36:'Secondary Left',0x37:'Secondary Right'}[addr])
  put(b,n,'reg','x',f'{addr:x}')
  put(b,n,'reset-gpios','x',pin,f'{g:x}','0')
  put(b,n,'reset-polarity','x','1')
 run('fdtoverlay','-i',b,'-o',m,o)
 assert get(m,U,'status')=='disabled' and get(m,I,'status')=='okay'
 assert get(m,'/soc@0/remoteproc@17300000','status')=='okay'
 for addr,g in mapping.items():
  n=I+f'/tfa98xx@{addr:x}'
  assert get(m,n,'status')=='disabled' and get(m,n,'reset-gpios','x').split()==[pin,f'{g:x}','0']
  assert get(m,n,'compatible')=='nxp,tfa9894 tfa,tfa98xx' and get(m,n,'#sound-dai-cells','x')=='1'
 import difflib
 diff='\n'.join(difflib.unified_diff(lines(a),lines(b),fromfile='known-digital-candidate.dts',tofile='speaker-pins-candidate.dts'))+'\n'
 (W/'speaker-pins-v2-candidate.diff').write_text(diff)
 new=b.read_bytes()
hh=bytearray(h)
struct.pack_into('<I',hh,1648,len(new))
hh[576:608]=pack['digest'](k,r,new)
out=bytes(hh)+b''.join(x.ljust(pack['align'](len(x)),b'\0') for x in (k,r,new))
assert len(out)<=len(raw);out=out.ljust(len(raw),b'\0')
assert pack['split'](out)==(bytes(hh),k,r,new)
assert bytes(hh)[:576]==h[:576] and bytes(hh)[608:1648]==h[608:1648] and bytes(hh)[1652:]==h[1652:]
with OUT.open('xb') as f:f.write(out)
assert sha(OUT.read_bytes())==sha(out)
print(json.dumps({'image_sha256':sha(out),'kernel_unchanged':True,'ramdisk_unchanged':True,'usb_cmdline_unchanged':True,'uart':U,'i2c':I,'unflashed':True,'codecs_disabled_pending_calibration':True}))
