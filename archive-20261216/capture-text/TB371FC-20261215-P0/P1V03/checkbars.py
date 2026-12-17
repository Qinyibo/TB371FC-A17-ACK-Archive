import subprocess as sp,sys,hashlib,json
from pathlib import Path
for arg in sys.argv[1:]:
 p=Path(arg+'.mp4')
 meta=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height,codec_name,avg_frame_rate,nb_frames','-of','json',str(p)]))['streams'][0]
 w,h,n=(3840,2160,60) if '4k' in arg else (1920,1080,90)
 assert meta['codec_name']=='h264' and meta['width']==w and meta['height']==h and int(meta['nb_frames'])==n
 raw=sp.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-threads','4','-i',str(p),'-vf','scale=128:64:flags=area','-pix_fmt','rgb24','-fps_mode','passthrough','-f','rawvideo','-'])
 assert len(raw)==128*64*n*3
 for i in range(n):
  for k in range(4):
   c=(k+i//10)%4
   off=((i*64+32)*128+k*32+16)*3
   pixel=raw[off:off+3]
   for j,v in enumerate(pixel):
    assert abs(v-(255 if j==c or c==3 else 0))<50,(arg,i,k,pixel)
 print(arg,meta['avg_frame_rate'],n,'color checks',4*n,'scaled hash',hashlib.sha256(raw).hexdigest()[:16])
