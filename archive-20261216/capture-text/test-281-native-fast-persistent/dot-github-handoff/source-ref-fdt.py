import gzip,hashlib,struct
from pathlib import Path
root=Path(r'D:\capture')
p281=root/'test-281-native-fast-persistent'
p246=root/'test-246-stock-kernel-gzip-control'
def fdt(path):
 b=path.read_bytes(); m,_,off,strings=struct.unpack_from('>4I',b)
 assert m==0xd00dfeed
 print(path.name,len(b),hashlib.sha256(b).hexdigest())
 stack=[]; nodes={}
 while True:
  k,=struct.unpack_from('>I',b,off); off+=4
  if k==1:
   end=b.index(0,off); stack.append(b[off:end].decode()); off=(end+4)&~3
   nodes['/'.join(stack)]={}
  elif k==2: stack.pop()
  elif k==3:
   sz,ofs=struct.unpack_from('>2I',b,off); off+=8
   start=strings+ofs; name=b[start:b.index(0,start)].decode()
   nodes['/'.join(stack)][name]=b[off:off+sz]; off=(off+sz+3)&~3
  elif k==4: pass
  elif k==9: break
  else: raise ValueError(k)
 for n,d in nodes.items():
  cmp=d.get('compatible',b'').rstrip(b'\0')
  if n.startswith(('/__symbols__','/__fixups__')): continue
  leaf=n.rsplit('/',1)[-1]
  if any(i in (leaf+' '+str(cmp)).lower() for i in ('nb7vpq','redriver','wsa881','tfa98','typec-mux')) or n.endswith('/remoteproc@17300000'):
   pr=lambda k:d.get(k,b'').rstrip(b'\0').decode(errors='replace')
   print(n,str(cmp),pr('status') or '(absent)',d.get('reg',b'').hex(), 'snd-sd/reset/enable:',[(k,v.hex()) for k,v in d.items() if k in ('qcom,spkr-sd-n-node','reset-gpio','enable-gpio','enable-gpios','enable')], 'ancestors:', [(i,x.get('status',b'').rstrip(b'\0').decode()) for i,x in nodes.items() if i and n.startswith(i+'/') and 'status' in x])
  if 'maximum-speed' in d and ('usb' in n or 'dwc3' in n): print('USB speed',n,d['maximum-speed'].rstrip(b'\0').decode(), 'status',d.get('status'))
for p in (p246/'runtime.dtb',p281/'runtime-fdt.dtb'): fdt(p)
for p in (p246/'test-246.img',p281/'test-281-native-fast-persistent.img'):
 b=p.read_bytes(); assert b[:8]==b'ANDROID!'
 length=struct.unpack_from('<I',b,8)[0]; page=struct.unpack_from('<I',b,36)[0]
 k=b[page:page+length]
 if k.startswith(b'\x1f\x8b'):
  import zlib
  k=zlib.decompressobj(31).decompress(k)
 a=k.find(b'IKCFG_ST'); z=k.find(b'IKCFG_ED',a)
 print(p.name, "IKCFG",a,z)
 if a!=-1 and z>a:
  config=gzip.decompress(k[a+8:z]).decode()
  for line in config.splitlines():
   if any(x in line for x in ('NB7VPQ904M','SND_SOC_WSA881','SND_SOC_TFA98','USB_DWC3_QCOM','REDRIVER','TYPEC_MUX','TYPEC_FSA')):
    print(line)

