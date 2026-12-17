from pathlib import Path
import hashlib,runpy,subprocess as S,tempfile,struct,json,re,difflib
R=Path('/mnt/d/capture')
root=R/'test-281-native-fast-persistent'
r2=R/'TB371FC-281-FULL-USB-R2'
d=root/'dot-adsp-r2-early-pas'; d.mkdir(exist_ok=True)
prior=root/'dot-adsp-probe-6'
early=root/'dot-adsp-earlyfw-8'
handoff=root/'dot-github-handoff'
f=runpy.run_path(str(handoff/'usb-r1/pack_usb_r1.py'))
split,align,digest=f['split'],f['align'],f['digest']
sha=lambda b:hashlib.sha256(b).hexdigest()
launch=R/'TB371FC-281-FULL-USB-R2/boot-normal-a.img'
base=launch.read_bytes()
assert sha(base)=='36ff107a7c043879fe9700fb951906bf3ca651b6df906bcd85defb5f1664225f'
head,k,rd,dt=split(base)
selected=r2/'dtbo-a.img'
assert sha(selected.read_bytes())=='c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372'
overlay=root/'dot-runtime-smoke-4/adsp-enable-only.DIAGNOSTIC.dtbo'
assert sha(overlay.read_bytes())=='60a26019d0cc08ab14c2158a7b8816c5b98a4b3a5c295cea96fc9b5721e88a8b'
abi=json.loads((prior/'pas-abi.json').read_text())
assert len(abi)==7 and abi[-1]['module']=='qcom_q6v5_pas' and not any(x['wrong'] for x in abi)
firmware={}
for line in (prior/'firmware.sha256').read_text().splitlines():
 h,name=line.split()
 assert re.fullmatch(r'adsp\.(mdt|b\d\d)',name)
 file=prior/'payload'/name; assert sha(file.read_bytes())==h
 firmware[name]=file
assert len(firmware)==20
ex=[]
for x in (early/'init-only.diff').read_text().splitlines():
 if x.startswith('+') and not x.startswith('+++'):ex.append(x[1:])
block='\n'.join(ex)+'\n'
assert block.startswith('# TB371FC_ADSP_EARLY_PROBE:') and len(block.splitlines())==80
anchor='exec /bin/tb371fc-android-guard handoff'
def unpack(src,wd):
 wd.mkdir()
 with src.open('rb') as fd:
  a=S.Popen(['gzip','-dc'],stdin=fd,stdout=S.PIPE)
  q=S.run(['cpio','--quiet','-idm','--no-absolute-filenames'],cwd=wd,stdin=a.stdout,check=True)
  a.stdout.close();assert a.wait()==0
def norm(a):return S.check_output(['dtc','-q','-s','-I','dtb','-O','dts',str(a)]).decode().splitlines()
with tempfile.TemporaryDirectory(prefix='tb371fc-r2-adsp-pas-') as t:
 w=Path(t); old=w/'old.gz'; old.write_bytes(rd)
 a=w/'base'; c=w/'candidate'; unpack(old,a)
 init=(a/'init').read_text(); assert init.count(anchor)==1
 fnew=w/'init.new'; fnew.write_text(init.replace(anchor,block+anchor))
 S.run(['sh','-n',str(fnew)],check=True)
 args=['--replace','init='+str(fnew)]
 additions=set()
 for name,f in firmware.items():
  kpath='lib/firmware/'+name; assert not (a/kpath).exists()
  args+=['--replace',kpath+'='+str(f)];additions.add(kpath)
 for line in abi:
  file=prior/'payload'/line['file']
  assert sha(file.read_bytes())==line['sha256']; kpath='bin/tb371fc-adsp-probe/'+line['file']; assert not (a/kpath).exists()
  args+=['--replace',kpath+'='+str(file)];additions.add(kpath)
 rnew=w/'new.gz'
 S.run(['python3','-B',str(handoff/'checkout/tools/ack-workflow/repack-initramfs.py'),str(old),'/var/tmp/tb371fc-222-fbe-quota.kgMWlt/usr/gen_init_cpio',str(rnew),*args],stdout=(d/'ramdisk-build.log').open('w'),check=True)
 unpack(rnew,c)
 def fingerprint(p):
  x={}
  import stat
  for f in p.rglob('*'):
   s=f.lstat(); name=str(f.relative_to(p))
   x[name]=(s.st_mode,s.st_uid,s.st_gid,s.st_rdev,sha(f.read_bytes()) if stat.S_ISREG(s.st_mode) else f.readlink().as_posix() if f.is_symlink() else None)
  return x
 oa,oc=fingerprint(a),fingerprint(c)
 assert set(oa)<=set(oc)
 assert {x for x in oa if oa[x]!=oc[x]}=={'init'}
 assert additions<=set(oc)-set(oa) and all(x in additions or oc[x][0]&0o170000==0o040000 for x in set(oc)-set(oa))
 p0=w/'old.dtb';p1=w/'new.dtb';p0.write_bytes(dt)
 S.run(['fdtoverlay','-i',str(p0),'-o',str(p1),str(overlay)],check=True)
 delta=list(difflib.unified_diff(norm(p0),norm(p1)))
 lines=[l.strip() for l in delta if l.startswith(('+','-')) and not l.startswith(('+++','---'))]
 assert len(lines)==2 and 'status = "disabled"' in lines[0] and 'status = "okay"' in lines[1]
 path='/soc@0/remoteproc@17300000'
 assert S.check_output(['fdtget',str(p1),path,'status']).strip()==b'okay'
 (d/'embedded-adsp-only.diff').write_text('\n'.join(delta)+'\n')
 r,dnew=rnew.read_bytes(),p1.read_bytes()
 h=bytearray(head);struct.pack_into('<I',h,16,len(r));struct.pack_into('<I',h,1648,len(dnew));h[576:608]=digest(k,r,dnew)
 buf=bytes(h)+b''.join(x.ljust(align(len(x)),b'\0') for x in (k,r,dnew))
 assert len(buf)<=len(base)
 buf=buf.ljust(len(base),b'\0')
 assert split(buf)==(bytes(h),k,r,dnew)
 target=d/'boot-r2-adsp-early-pas-OFFLINE.img'
 with target.open('xb') as out:out.write(buf)
 assert target.read_bytes()==buf
 (d/'SHA256SUMS').write_text(sha(buf)+'  '+target.name+'\n')
 print('OFFLINE_R2_ADSP_PAS',sha(buf),target,flush=True)
 print('unchanged kernel',sha(k),'validated 20 ADSP files, 7 PAS modules, one FDT property; no audio amp activation',flush=True)
