import re,hashlib,sys,json,subprocess as sp
from pathlib import Path
base=Path(sys.argv[1])
def inspect(tag):
 file=base/(tag+'.hevc')
 log=(base/(tag+'.log')).read_text()
 seq=[tuple(int(x) for x in row) for row in re.findall(r'^seq=(\d+) bytes=(\d+) pts=(\d+)',log,re.M)]
 n,returned,out,w,h=map(int,re.search(r'EOS input=(\d+) returned=(\d+) output=(\d+) visible=(\d+)x(\d+)',log).groups())
 assert n==returned==out and len(seq)==n+1 and seq[-1]==(n,0,0)
 assert sum(l for i,l,p in seq)==file.stat().st_size
 assert [i for i,l,p in seq]==list(range(n+1))
 assert [p for i,l,p in seq[:-1]]==[1000000+i*1000000//30 for i in range(n)]
 assert all(l>0 for i,l,p in seq[:-1])
 verify(file,seq[:-1],w,h,n)
def verify(file,seq,w,h,n):
 base=file.parent
 tag=file.stem
 stream=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,profile,width,height,pix_fmt,level:packet=size,pos','-of','json',file],timeout=14))
 s,=stream['streams']
 assert (s['width'],s['height'],s['codec_name'],s['profile'],s['pix_fmt'])==(w,h,'hevc','Main','yuv420p'),s
 data=file.read_bytes()
 packets=stream['packets']
 assert len(packets)==n
 # The V4L2 buffers here use 4-byte Annex B delimiters. FFmpeg can
 # consume the leading zero as trailing_zero_8bits of the prior unit.
 pos=cursor=0
 for packet,(idx,length,pts) in zip(packets,seq):
  ffpos=int(packet['pos'])
  assert ffpos==cursor
  assert data[pos:pos+4]==b'\0\0\0\1'
  assert ffpos in (pos,pos+1) and data[ffpos:pos+4].endswith(b'\0\0\1')
  cursor+=int(packet['size'])
  pos+=length
 assert pos==cursor==len(data)
 (base/(tag+'.hevc.info')).write_text(''.join(f'{l} 0 {p}\n' for i,l,p in seq))
 bars=[[60,102,240],[170,42,26],[32,240,118],[235,128,128]]
 def error(raw,frame):
  maxerr=0
  for j in range(3):
   stride=w if not j else w//2
   height=h if not j else h//2
   off=[0,w*h,w*h*5//4][j]
   for k in range(4):
    for y in (8,height//2,height-9):
     v=raw[off+stride*y+stride*(2*k+1)//8]
     maxerr=max(maxerr,abs(v-bars[(k+frame)%4][j]))
  return maxerr
 worst=0;hashes=[]
 with sp.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-threads','4','-i',file,'-pix_fmt','yuv420p','-fps_mode','passthrough','-f','rawvideo','pipe:1'],stdout=sp.PIPE) as p:
  for idx in range(n):
   raw=p.stdout.read(w*h*3//2)
   assert len(raw)==w*h*3//2
   worst=max(worst,error(raw,idx))
   if idx==0:assert error(raw,idx+1)>64
   hashes.append(hashlib.sha256(raw).hexdigest())
  assert not p.stdout.read(1)
  assert p.wait(timeout=8)==0
 assert worst<=12,worst
 (base/(tag+'.sha256')).write_text('\n'.join(hashes)+'\n')
 print(tag,s,'frames',n,'PTS exact, max YUV sample error',worst,flush=True)
if __name__=='__main__':
 for name in sys.argv[2:]:inspect(name)
