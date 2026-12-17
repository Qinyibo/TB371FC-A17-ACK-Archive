from device import guard,sha,adb,shell
from pathlib import Path
import re,subprocess as sp,shlex,sys
entry=sys.argv[1]
tag=sys.argv[2]
assert entry in ('checkstore','checkstream') and re.fullmatch(r'[a-z0-9-]+',tag)
log=Path(tag+'.log'); assert not log.exists()
files=[entry,'libv4l2_codec2_v4l2.so','libv4l2_codec2_components.so']
streams=['native-'+str(h)+'.hevc'+s for h in (1080,2160) for s in ('','.csd')] if entry=='checkstream' else []
identity=guard()
tmp=shell('mktemp -d /dev/venus-native.XXXXXXXX')
assert re.fullmatch('/dev/venus-native[.][a-zA-Z0-9]{8}',tmp)
print(tmp,flush=True)
try:
 shell('chown shell:shell '+tmp)
 for f in files:sp.run(adb+['push','c2/'+f,tmp+'/'],check=True,timeout=10,capture_output=True)
 shell(f'cd {tmp};chown root:root . {" ".join(files)}; chmod 0700 .;chmod 0400 {" ".join(files)};chmod 0500 {entry}')
 for f in files: assert sha('c2/'+f)==shell(f'sha256sum {tmp}/'+f).split()[0]
 pre=f'cd {tmp};export LD_LIBRARY_PATH={tmp}:/system/lib64:/vendor/lib64:/vendor/lib64/hw;'
 libs=shell(pre+f'/system/bin/linker64 --list {tmp}/{entry}')
 Path(tag+'.libs').write_text(libs+'\n')
 assert all(tmp+'/'+f in libs for f in files[1:]),libs[:400]
 assert 'libbinder.so => /system/lib64/libbinder.so' in libs
 assert 'libv4l2_codec2_common.so => /vendor/lib64/libv4l2_codec2_common.so' in libs
 r=sp.run(adb+['shell','-T','su 0 sh -c '+shlex.quote('set -eu; '+pre+f'exec {tmp}/{entry}')],text=True,timeout=30,capture_output=True)
 log.write_text(r.stdout+r.stderr)
 print('direct exit',r.returncode,r.stdout[:700],r.stderr[:300])
 r.check_returncode()
 for item in streams:
  src=tmp+'/'+item
  dst=Path(tag+'-'+item)
  assert 0<int(shell('stat -c %s '+src))<4000000
  with dst.open('xb') as out:
   sp.run(adb+['exec-out','su 0 cat '+src],stdout=out,check=True,timeout=8)
  assert sha(dst)==shell('sha256sum '+src).split()[0]
  print(item,sha(dst))
finally:
 shell(f'cd {tmp};for p in {" ".join(files+streams)};do if test -f "$p";then rm "$p";fi;done;cd /dev;rmdir {tmp}')
 assert identity==guard()
