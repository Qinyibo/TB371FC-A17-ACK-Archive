from pathlib import Path
import re,subprocess as sp,hashlib,shlex,sys
adb=['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A']
def shell(cmd,t=12):
 r=sp.run(adb+['shell','-T','su 0 sh -c '+shlex.quote('set -eu; '+cmd)],text=True,capture_output=True,timeout=t)
 if r.returncode: raise RuntimeError((r.returncode,r.stdout[-700:],r.stderr[-500:]))
 return r.stdout.strip()
def sha(p):
 return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def guard():
 status=shell('getprop ro.serialno; getprop ro.product.board; getprop sys.boot_completed; cat /sys/class/video4linux/video1/name;cat /sys/class/net/wlan0/operstate; cat /sys/class/backlight/panel0-backlight/bl_power; cat /sys/class/power_supply/mm8013/{temp,capacity};cat /proc/sys/kernel/random/boot_id;pidof system_server;pidof android.hardware.media.c2-default-service;cat /proc/uptime').splitlines()
 if status[:6]!=['TB371FC-UNIT-A','spinel','1','qcom-venus-encoder','up','4'] or not 0<int(status[6])<380 or int(status[7])<20: raise ValueError(status[:8])
 print("dark; temp",status[6],"battery",status[7],"uptime",status[-1].split()[0],flush=True)
 return status[8:11]
def run(tag,args):
 assert re.fullmatch('[a-z0-9-]+',tag)
 log=Path(tag+'.log')
 assert not log.exists()
 identity=guard()
 d=shell('mktemp -d /dev/venusenc.XXXXXXXX')
 assert re.fullmatch('/dev/venusenc[.][a-zA-Z0-9]{8}',d)
 print(d,flush=True)
 try:
  shell('chown shell:shell '+d)
  sp.run(adb+['push','venc',d+'/'],check=True,timeout=10)
  assert shell('sha256sum '+d+'/venc').split()[0]==sha('venc')
  try:
   result=shell("cd "+d+";chmod 0500 venc; ./venc "+shlex.join(args),32)
  except RuntimeError as e:
   log.write_text(str(e))
   raise
  log.write_text(result+'\n')
  print(result[:330],result[-226:] if len(result)>330 else '')
  if args:
   f=Path(tag+'.hevc')
   n=int(shell('stat -c %s '+d+'/stream.hevc'))
   assert 0<n<8000000
   with f.open('xb') as target:
    sp.run(adb+['exec-out','su 0 cat '+d+'/stream.hevc'],timeout=12,stdout=target,check=True)
   assert f.stat().st_size==n and sha(f)==shell('sha256sum '+d+'/stream.hevc').split()[0]
   print('sha256',sha(f))
 finally:
  shell('cd '+d+'; for p in venc stream.hevc;do if test -f "$p";then rm "$p";fi;done;cd /dev;rmdir '+d)
  assert identity==guard()
if __name__=='__main__': run(sys.argv[1],sys.argv[2:])
