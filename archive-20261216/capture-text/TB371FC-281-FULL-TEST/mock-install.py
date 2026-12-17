import hashlib,importlib.util,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
src=Path(sys.argv[1])
spec=importlib.util.spec_from_file_location('rom_install',src)
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
records=[]
class Fake:
 def __init__(self,serial): self.serial=serial
 def var(self,k): return '0x10000'
 def bootloader(self): records.append(('getvars',))
 def f(self,*a): records.append(a); return ('','')
 def a(self,*a,**kw): records.append(a); return ''
m.Runner=Fake
m.recovery=lambda a,b=None:'fake-boot-id'
m.wait_for=lambda fn:fn()
m.offer=lambda prompt,token: records.append(('confirmation',token))
m.path_for=lambda a,n,b:('/mock/'+n,m.PHYSICAL.get(n,m.LOGICAL.get(n,(65536,0))[0]))
m.write=lambda a,p,item,b:records.append(('verified logical or metadata',p))
def fake_backup(a,part,path,n,root):
 f=root/(part+'.before.bin')
 if part=='vbmeta_a': 
  b=bytearray(65536);b[:4]=b'AVB0';b[112:120]=(1234).to_bytes(8,'big')
  f.write_bytes(b)
 return {'file':f.name,'sha256':'1'*64,'bytes':n}
def fake_hash(a,path,n,offset=0):
 if any('of=/mock/userdata' in z for arg in records if arg[0]=='shell' for z in arg):
  return hashlib.sha256(bytes(8192)).hexdigest()
 return '1'*64
m.backup=fake_backup;m.hash_remote=fake_hash
base=src.parent
payload={n:(base/n,4096,'0'*64) for n in m.REQUIRED}
with tempfile.TemporaryDirectory() as td:
 d=Path(td)/'backup'
 m.install(SimpleNamespace(serial='MOCK001',preflight_only=True,backup_dir=str(d)),payload)
 assert records==[('getvars',)],records
 records.clear()
 m.install(SimpleNamespace(serial='MOCK001',preflight_only=False,backup_dir=str(d)),payload)
 assert [r[1] for r in records if r[0]=='flash']==['dtbo_a','boot_a','vbmeta_a']
 assert [r[1] for r in records if r[0]=='verified logical or metadata']==['system_a','vendor_a','metadata']
 assert records.index(('confirmation','ERASE-MOCK001'))<records.index(('verified logical or metadata','system_a'))
 assert records.index(('confirmation','TEST-AVB'))<records.index(('verified logical or metadata','system_a'))
 x=(d/'vbmeta-test-device.img').read_bytes()
 assert int.from_bytes(x[112:120],'big')==1234
 assert int.from_bytes(x[120:124],'big')==3
 print('Mock passes: read-only preflight, confirmed writes whitelist, preserves rollback index')
 records.clear(); m.offer=lambda *_: (_ for _ in ()).throw(RuntimeError('declined'))
 try: m.install(SimpleNamespace(serial='MOCK001',preflight_only=False,backup_dir=str(d)),payload)
 except RuntimeError as exc: assert str(exc)=='declined'
 else: raise AssertionError('did not reject')
 assert records==[('getvars',)],records
 print('Mock passes: cancellation makes no device write or reboot')

