import collections,csv,gzip,hashlib,re,struct,zlib
from pathlib import Path
p=Path(__file__).resolve().parent
root=Path(r'D:\capture')
def extract(f):
 b=f.read_bytes()
 assert b[:8]==b'ANDROID!'
 length=struct.unpack_from('<I',b,8)[0]; page=struct.unpack_from('<I',b,36)[0]
 k=b[page:page+length]
 if k.startswith(b'\x1f\x8b'): k=zlib.decompressobj(31).decompress(k)
 a=k.index(b'IKCFG_ST'); z=k.index(b'IKCFG_ED',a)
 c=gzip.decompress(k[a+8:z])
 print(f.name,len(c),hashlib.sha256(c).hexdigest())
 for s in k.split(b'Linux version ')[1:2]:
  print('Linux version',s.split(b'\x00')[0][:230].decode(errors='replace'))
 return c.decode()
def symbols(s):
 d={}
 for l in s.splitlines():
  m=re.fullmatch(r'(CONFIG_\w+)=(.*)',l)
  m2=re.fullmatch(r'# (CONFIG_\w+) is not set',l)
  if m or m2:
   key,v=m.groups() if m else (m2.group(1),'n')
   if key in d: raise ValueError(key)
   d[key]=v
 return d
def diff(a,b):
 return [(k,a.get(k,'absent'),b.get(k,'absent')) for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)]
stock=symbols(extract(root/'test-246-stock-kernel-gzip-control'/'test-246.img'))
exact=symbols(extract(p/'smith-v2.2-pure.img'))
inputs=symbols((p/'smith-v2.2.txt').read_text())
old=symbols((p/'tb371fc_config-n86.txt').read_text())
for name,a,b in [('stock-vs-release',stock,exact),('published-vs-release',inputs,exact),('stock-vs-n86',stock,old)]:
 d=diff(a,b)
 print(name,len(a),len(b),len(d))
 def f(v): return 'value' if v not in ['n','y','m','absent'] else v
 print(collections.Counter((f(x),f(y)) for _,x,y in d))
 if name=='published-vs-release': print([i[0] for i in d][:35])
 if name=='stock-vs-release':
  with (p/'full-local-only.tsv').open('w',encoding='utf-8',newline='') as out:
   writer=csv.writer(out,delimiter='\t',lineterminator='\n')
   writer.writerow(('symbol','stock_246','smith_v2_2_pure'))
   writer.writerows(d)
  for k,x,y in d:
   if re.search('PALADIN|Q706|SPINEL|TB371|REDRIVER|TFA98|WSA88|FINGER|GOODIX|NOVATEK|NT36|CNSS_QCA6390|NVT|KTZ8866|SUSPEND|QPNP_SMB|DWC3|DRM_MSM|KSU',k):
    print(k,x,y)
  for k in sorted(stock.keys()|exact.keys()):
   if re.search('PALADIN|Q706|SPINEL|TB371',k) and stock.get(k)==exact.get(k): print('same',k,stock.get(k))

backup=Path(r'D:\TB371FC-work\backup_device_20260920')
runtime=gzip.decompress((backup/'live_config.gz').read_bytes())
print('historical live config',hashlib.sha256(runtime).hexdigest())
oldboot=extract(backup/'boot_a.img')
print('live vs boot exact',runtime==oldboot.encode(),'normalized',len(diff(symbols(runtime.decode()),symbols(oldboot))))
for name,v in [
 ('zui15_archive',Path(r'D:\TB371FC-work\analysis\zui15-boot.config').read_bytes()),
 ('community_zui16',next(Path(r'D:\TB371FC-work\analysis').glob('community_stock_zui16*.config')).read_bytes()),
 ('historical_live',runtime)]:
 a=symbols(v.decode()); di=diff(a,exact)
 print(name,hashlib.sha256(v).hexdigest(),len(a),len(di),collections.Counter((f(x),f(y)) for _,x,y in di))
 for k,x,y in di:
  if re.search('PALADIN|Q706|SPINEL|TB371|REDRIVER|TFA98|WSA88|FINGER|GOODIX|NOVATEK|NT36|CNSS_QCA6390|NVT|KTZ8866|SUSPEND|QPNP_SMB|DWC3|DRM_MSM|KSU|IKCONFIG',k):
   print(k,x,y)
z=symbols(runtime.decode())
d=diff(z,exact)
with (p/'tb371fc-zui16-vs-smith-v2.2.tsv').open('w',encoding='utf-8',newline='') as out:
 w=csv.writer(out,delimiter='\t',lineterminator='\n',quoting=csv.QUOTE_NONE)
 w.writerow(('symbol','zui16_runtime','smith_v2_2_pure'))
 def safe(s):
  return s if s in ('y','m','n','absent') or re.fullmatch(r'[-+]?(?:\d+|0x[0-9A-Fa-f]+)',s) else '(string changed)'
 for k,x,y in d: w.writerow((k,safe(x),safe(y)))
print('ZUI boot backup SHA256',hashlib.sha256((backup/'boot_a.img').read_bytes()).hexdigest())
print('explicit paladin',[(k,z.get(k),exact.get(k)) for k in z.keys()|exact.keys() if re.search('PALADIN|Q706', k)])
print('stock novatek',[(k,z.get(k),exact.get(k)) for k in sorted(z.keys()|exact.keys()) if 'NOVATEK' in k or 'NOVA' in k or 'NT36' in k])

