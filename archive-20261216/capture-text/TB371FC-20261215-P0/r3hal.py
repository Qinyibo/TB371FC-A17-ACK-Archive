from p0device import *
target='/vendor/etc/powerhint.json'
probe='/dev/r3hint.json'
node='/dev/cpuctl/top-app/cpu.uclamp.min'
label='vendor.power-aidl'
def pid():return sh('getprop init.svc_debug_pid.'+label)
def switch():
 old=pid();root('setprop ctl.restart '+label)
 until=time.monotonic()+12
 while time.monotonic()<until:
  new=pid()
  if new and new!=old and sh('service check android.hardware.power.IPower/default').endswith(': found'):
   state=root(f'cat /proc/{new}/attr/current;grep -e ^Uid -e CapEff /proc/{new}/status; ls -lZ '+node)
   check('hal_power_default' in state and '1000' in state,state)
   print(new,state)
   log('r3hal.jsonl',[new,state,snap()])
   return
 raise RuntimeError('HAL not registered')
def hashfile(f):return root('sha256sum '+f).split()[0]
def restore():
 root('umount '+target)
 check(hashfile(target)==Path('r3old.sha').read_text(),'restore config')
 switch()
 orig=Path('r3old.min').read_text()
 root('echo '+orig+' > '+node+'; chown 0:0 '+node+'; chmod 0644 '+node+'; rm '+probe)
 check(sh('cat '+node)==orig,'restore')
 print(root('ls -lZ '+node))
if sys.argv[1]=='restore':
 restore()
elif sys.argv[1]=='apply':
 check(root('stat -c %u:%g:%a '+node)=='0:0:644','owner')
 check(sh('cat '+node)=='0.00','clamp')
 check(root('test ! -e '+probe+'; echo ready')=='ready','temp')
 Path('r3old.min').write_text(sh('cat '+node))
 Path('r3old.sha').write_text(hashfile(target))
 obj=json.loads(sh('cat '+target))
 check(not any(n['Path']==node for n in obj['Nodes']),'duplicate')
 obj['Nodes'].append(dict(Name='TopAppUclampMin',Path=node,Values=['30','0'],DefaultIndex=1,ResetOnInit=True))
 for h,d in [('INTERACTION',100),('LAUNCH',600),('ADPF_CPU',14)]:
  obj['Actions'].append(dict(PowerHint=h,Node='TopAppUclampMin',Duration=d,Value='30'))
 raw=json.dumps(obj,indent=2).encode()
 Path('r3candidate.json').write_bytes(raw)
 root('echo '+base64.b64encode(raw).decode()+' | base64 -d > '+probe+'; chmod 0444 '+probe+'; chcon u:object_r:vendor_tb_power_config:s0 '+probe)
 check(hashfile(probe)==hashlib.sha256(raw).hexdigest(),'temp hash')
 root('mount -o bind '+probe+' '+target)
 try:
  check(hashfile(target)==hashfile(probe),'mount')
  root('chown 1000:1000 '+node+'; chmod 0644 '+node)
  switch()
 except BaseException:
  restore()
  raise
else:raise ValueError(sys.argv)
