# Host-only fixture. No device paths or userdata input.
import os, re, subprocess, struct, zlib, hashlib
from pathlib import Path
root=Path.cwd()
assert root.parent==Path("/tmp") and root.name.startswith("tb371fc-fs48.")
hb=Path(os.environ["HB"])
def read32(b,o):return struct.unpack_from("<I",b,o)[0]
def crc(b):return zlib.crc32(b,0xffffffff^0xf2f52010)^0xffffffff
def run(path,tag,args):
 p=subprocess.run([hb/"fsck.f2fs",*args,path],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30)
 (root/(tag+".log")).write_bytes(p.stdout)
 return p.returncode
def sha(b):return hashlib.sha256(b).hexdigest()
orig=Path("clean.img").read_bytes()
assert len(orig)==160*1024**2 and read32(orig,1024)==0xf2f52010
assert re.search(r'segno:\s+5\s+vblocks:512\s+seg_type:1',Path('dump_sit').read_text())
assert read32(orig,1024+88)==3584 and read32(orig,1024+92)==4096
off=(3584+5)*4096+4091
assert orig[off]==0
payload=slice((4096+5*512)*4096,(4096+6*512)*4096)
for key,bad,stop in [('clean',False,False),('bad_only',True,False),('with_stop',True,True)]:
 f=root/(key+'-test.img')
 b=bytearray(orig)
 if bad:b[off]=120
 if stop:
  for base in [1024,5120]:
   assert read32(b,base+3068)==crc(b[base:base+3068])
   b[base+3068-258-16-32+4]=1
   struct.pack_into('<I',b,base+3068,crc(b[base:base+3068]))
 with f.open('xb') as out:out.write(b)
 rc=run(f,key+'-auto',['-a','-c','10000','--debug-cache'])
 after=f.read_bytes()
 dry=run(f,key+'-verify',['-f','--dry-run'])
 print(key,'auto_rc',rc,'footer',b[off],'->',after[off],'same_data_segment',sha(after[payload])==sha(orig[payload]),'verify_rc',dry,flush=True)
 assert sha(f.read_bytes())==sha(after)

