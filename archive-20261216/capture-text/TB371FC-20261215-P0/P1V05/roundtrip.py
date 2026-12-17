from device import adb,sha,shell,guard
from pathlib import Path
import subprocess as sp,re,sys
def check(tag,run=''):
 assert re.fullmatch('[a-z0-9-]+',tag)
 assert not run or re.fullmatch('[a-z0-9-]+',run)
 dest=Path(tag+run+'.c2.log')
 assert not dest.exists()
 names=['probe.jar']
 if tag=='list':
  operation='EncoderList'
 else:
  inputfile=tag+'.hevc'
  meta=inputfile+'.info'
  names.extend([inputfile,meta])
  timestamps=[int(line.split()[2]) for line in Path(meta).read_text().splitlines()]
  n=len(timestamps)
  native=re.fullmatch(r'(stream-\d+)-native-(1080|2160)',tag)
  if native:
   w,h=re.search(r'create (\d+)x('+native[2]+r') rc=0',Path(native[1]+'.log').read_text()).groups()
  else:
   w,h=re.search(' visible=(\\d+)x(\\d+) ',Path(tag+'.log').read_text()).groups()
  operation=f'VenusMediaCodecProbe c2.v4l2.hevc.decoder --hash-buffer {inputfile} {w} {h} {n} pixels {n}'
 identity=guard()
 tmp=shell("mktemp -d /dev/venus-dec.XXXXXXXX")
 assert re.fullmatch('/dev/venus-dec[.][a-zA-Z0-9]{8}',tmp)
 print(tmp,flush=True)
 try:
  shell('chown shell:shell '+tmp)
  for name in names:
   sp.run(adb+['push',name,tmp+'/'],check=True,timeout=10)
   assert sha(name)==shell('sha256sum '+tmp+'/'+name).split()[0]
  try:
   result=shell(f'cd {tmp};chmod 0444 probe.jar; CLASSPATH={tmp}/probe.jar app_process /system/bin {operation}',35)
  except RuntimeError as e:
   dest.write_text(str(e))
   raise
  dest.write_text(result+'\n')
  if tag=='list':
   print(result)
   return
  print(result[:335],result[-90:])
  assert f'PASS component=c2.v4l2.hevc.decoder decoded_frames={n} eos=true' in result
  actual=[(int(k),int(v)) for k,v in re.findall(r'^FRAME (\d+) (-?\d+)$',result,re.M)]
  assert actual==list(enumerate(timestamps)),actual[:3]
  pix=shell('cat '+tmp+'/pixels')
  Path(tag+run+'.c2.sha256').write_text(pix+'\n')
  assert len(pix.splitlines())==n and pix.splitlines()==Path(tag+'.sha256').read_text().splitlines()
  print(tag,'hardware pixel hashes and PTS',n,'verified')
 finally:
  shell(f'cd {tmp}; for p in {" ".join(names)} pixels;do if test -f "$p";then rm "$p";fi;done;cd /dev;rmdir {tmp}')
  assert identity==guard()
if __name__=='__main__':
 for tag in sys.argv[1:]:check(tag)
