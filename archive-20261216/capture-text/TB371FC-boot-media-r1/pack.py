import gzip, hashlib, pathlib, struct, sys
out, layer, ref = map(pathlib.Path, sys.argv[1:])
b=ref.read_bytes()
assert hashlib.sha256(b).hexdigest()=='ab648050d71b4e9830c326ef30ef1e70b3e6b32a6c7efbc38e56e4c11a5cdcf3'
u=lambda p:struct.unpack_from('<I',b,p)[0]
page=u(36)
align=lambda n:(n+page-1)//page*page
assert page==4096 and u(40)==2 and u(24)==u(1632)==0
hdr=bytearray(b[:page])
k=b[page:page+u(8)]
r0=page+align(len(k)); oldr=b[r0:r0+u(16)]
dt0=r0+align(len(oldr)); dt=b[dt0:dt0+u(1648)]
assert not any(b[dt0+len(dt):])
def boot_id(r):
 h=hashlib.sha1()
 for x in (k,r,b'',b'',dt):
  h.update(x); h.update(struct.pack('<I',len(x)))
 return h.digest()
assert b[576:596]==boot_id(oldr)
raw=gzip.decompress(oldr)
def scan(buf):
 i=0
 while True:
  head=buf[i:i+110]; assert head[:6]==b'070701'
  fields=[int(head[j:j+8],16) for j in range(6,110,8)]
  size, ns=fields[6],fields[11]
  name=buf[i+110:i+110+ns-1].decode()
  start=(i+110+ns+3)&~3
  end=(start+size+3)&~3
  yield name, fields, buf[start:start+size], buf[i:end]
  if name=='TRAILER!!!': break
  i=end
entries=list(scan(raw))
def put(n,f,d):
 f=list(f); n=n.encode()+b'\0'; f[6]=len(d); f[11]=len(n)
 start=b'070701'+b''.join(f'{x:08x}'.encode() for x in f)+n
 return start+b'\0'*((-len(start))%4)+d+b'\0'*((-len(d))%4)
patch="""# Optional read-only camera/audio layer; leave the original vendor layer intact.
if (
    l=/sys/class/block/loop6
    [ ! -e "$l/loop/backing_file" ] &&
    IFS=: read -r major minor < "$l/dev" &&
    [ "$major" = 7 ] &&
    "$bb" mknod -m 0600 /dev/tb371fc-media-loop b "$major" "$minor" &&
    "$bb" losetup -r /dev/tb371fc-media-loop /bin/boot-media.erofs &&
    read -r media_ro < "$l/ro" && [ "$media_ro" = 1 ] &&
    "$bb" mkdir -p /tb371fc-media-layer &&
    "$bb" mount -t erofs -o ro,nosuid,nodev,noexec /dev/tb371fc-media-loop /tb371fc-media-layer
); then
    "$bb" mount -t tmpfs -o mode=0755,nodev,nosuid tmpfs /tb371fc-media-fstab &&
    "$bb" sed 's@lowerdir=/postinstall:/vendor@lowerdir=/tb371fc-media-layer:/postinstall:/vendor@' /fstab.tb371fc > /tb371fc-media-fstab/fstab.tb371fc &&
    "$bb" grep -q 'lowerdir=/tb371fc-media-layer:/postinstall:/vendor' /tb371fc-media-fstab/fstab.tb371fc &&
    "$bb" mount --bind /tb371fc-media-fstab/fstab.tb371fc /fstab.tb371fc &&
    log 'TB371FC_BOOT_MEDIA_LAYER_MOUNTED' ||
    log 'TB371FC_BOOT_MEDIA_LAYER_FSTAB_SKIPPED'
else
    log 'TB371FC_BOOT_MEDIA_LAYER_SKIPPED'
fi
"""
ino=max(f[0] for _,f,_,_ in entries)+1
parts=[]
for name,f,d,chunk in entries:
 if name=='init':
  before=d.decode(); anchor="log 'TB371FC_NATIVE_VENDOR_RAM_LAYER_MOUNTED'\n"
  assert before.count(anchor)==1
  after=before.replace(anchor,anchor+patch,1)
  (out.parent/'init-integrated').write_text(after)
  parts.append(put(name,f,after.encode()))
 elif name=='fstab.tb371fc':
  assert d.count(b'lowerdir=/postinstall:/vendor')==1
  parts.append(chunk)
 elif name=='TRAILER!!!':
  parts.append(put('tb371fc-media-fstab',[ino,0o40755,0,0,2,0,0,0,0,0,0,0,0],b''))
  parts.append(put('bin/boot-media.erofs',[ino+1,0o100644,0,0,1,0,0,0,0,0,0,0,0],layer.read_bytes()))
  parts.append(chunk)
 else:
  parts.append(chunk)
newraw=b''.join(parts)
orig={n:c for n,_,_,c in entries}
new={n:c for n,_,_,c in scan(newraw)}
assert set(new)-set(orig)=={'bin/boot-media.erofs','tb371fc-media-fstab'}
assert {n for n in orig if orig[n]!=new[n]}=={'init'}
r=gzip.compress(newraw,compresslevel=6,mtime=0)
struct.pack_into('<I',hdr,16,len(r));hdr[576:596]=boot_id(r)
pp=lambda x:x+b'\0'*(align(len(x))-len(x))
result=bytes(hdr)+pp(k)+pp(r)+pp(dt); assert len(result)<len(b)
out.write_bytes(result+b'\0'*(len(b)-len(result)))
print(hashlib.sha256(out.read_bytes()).hexdigest(),out)