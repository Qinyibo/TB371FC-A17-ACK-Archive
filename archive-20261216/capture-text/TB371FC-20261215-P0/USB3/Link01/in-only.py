import subprocess as sp,re
ad='D:/TB371FC/platform-tools/adb.exe'
import wireless_events as obs
devs=obs.devices()
guid,addr=obs.endpoints(obs.call("mdns","services"))
ip=next(k for k in devs if k==addr or k.split(".")[0]==guid)
identity=obs.verify(ip,obs.identity(obs.SERIAL))
import sys,shlex,time,hashlib,json,os,tempfile
from pathlib import Path
usb=[ad,'-s','TB371FC-UNIT-A']
tls=[ad,'-s',ip]
tag,screen,size=sys.argv[1:4]
assert re.fullmatch('[a-z][a-z0-9-]{1,30}',tag)
root=Path(tag).resolve()
root.mkdir()
out=root/'events.jsonl'
def record(k,x):
 s=json.dumps([k,round(time.perf_counter(),5),round(time.time(),4),x],ensure_ascii=True)
 with out.open('a',encoding='utf-8') as w:print(s,file=w)
 if k not in ('sample','traces','windows'): print(k,str(x)[:184],flush=True)
def sh(cmd,via=tls,sec=7):
 r=sp.run(via+['shell','-T','su 0 sh -c '+shlex.quote("set -eu; set -o pipefail; "+cmd)],capture_output=True,text=True,timeout=sec)
 if r.returncode:raise RuntimeError((r.returncode,(r.stdout+r.stderr)[-370:].replace(ip,'tablet')))
 return r.stdout.strip()
def snapshot(t):
 cmd='cat /proc/uptime; cat /sys/class/udc/*/{state,current_speed}; cat /sys/class/backlight/panel0-backlight/{bl_power,brightness}; grep dwc3 /proc/interrupts; pidof adbd; pidof system_server; cat /sys/class/power_supply/mm8013/{capacity,voltage_now,current_now,temp}; cat /sys/class/typec/port0/orientation; cat /sys/class/net/wlan0/operstate; cat /sys/power/suspend_stats/{success,fail};grep MemAvailable /proc/meminfo'
 record(t,sh(cmd).split())
def etw(args):
 r=sp.run(['logman',*args],capture_output=True,timeout=12)
 record('windows',r.stdout.decode('mbcs','replace')[-240:])
 if r.returncode:raise RuntimeError((args,r.stdout.decode('mbcs','replace')[-175:]))
def collect(name,cmd):
 s=sh(cmd,sec=14)
 (root/(name+'.txt')).write_text(s+'\n',encoding='utf8')
 record('traces',[name,len(s)])
name='tb371fc-'+tag
fs='/sys/kernel/tracing/instances/tb371fc_bulk'
ep="unshare -m sh -c 'set -eu; mount -o rprivate none /; mount -t debugfs -o ro,nosuid,nodev,noexec debugfs /sys/kernel/debug; cd /sys/kernel/debug/usb/a600000.usb; cat /proc/uptime; grep dwc3 /proc/interrupts; cat link_state; grep -E \"DSTS|DCFG|DCTL|DALEPENA|GEVNTCOUNT|GUSB2PHYCFG.0|GUSB3PIPECTL.0\" regdump; for d in ep1out ep1in;do echo \"$d\"; cat \"$d/transfer_type\"; if test -f \"$d/trb_ring\";then cat \"$d/trb_ring\";fi;done; cd /; umount /sys/kernel/debug'"
key='getprop ro.serialno;getprop ro.product.board;getprop ro.boot.slot_suffix;getprop sys.boot_completed;cat /proc/sys/kernel/random/boot_id;pidof adbd;pidof system_server'
ident=sh(key)
assert ident==sh(key,usb) and ident.split()[:4]==['TB371FC-UNIT-A','spinel','_a','1']
assert sh('cat /config/usb_gadget/g1/idProduct')=='0x4ee7'
assert sh('cat /sys/class/udc/*/state')=='configured'
assert sh('cat /sys/class/backlight/panel0-backlight/bl_power')=={'on':'0','off':'4'}[screen]
assert int(sh('cat /sys/class/power_supply/mm8013/capacity'))>=20
record('session', [hashlib.sha256(ident.encode()).hexdigest(),ident.split()[-2:]])
assert sh('cat /sys/class/udc/*/current_speed;cat /sys/class/typec/port0/orientation').split()==['high-speed','reverse']
assert int(sh('cat /sys/class/power_supply/mm8013/temp'))<355
import shutil
assert shutil.disk_usage(root).free > 4*1024**3
server=sp.check_output([ad,'server-status'],text=True,timeout=6)
assert 'platform-tools' in server
record('adb',[l for l in server.splitlines() if 'usb_backend' in l or 'version:' in l])
assert size=="gib"
n=1073741824
assert n//1024 + 1024*1024 < int(sh("df -k /dev|tail -1").split()[3])
assert n//1024 + 2048*1024 < int(sh("grep MemAvailable /proc/meminfo").split()[1])

assert not sh("if test -e "+fs+"; then echo busy; fi")
control="""cd """+fs+"""
echo 0 > tracing_on
echo boot > trace_clock
echo 16384 > buffer_size_kb
for e in dwc3_gadget_giveback; do
 echo 'name == "ep1out" || name == "ep1in"' > events/dwc3/$e/filter
 echo 1 > events/dwc3/$e/enable
done

echo 1 > tracing_on"""
def snapstall():
 snapshot('stall')
 collect('trbs',ep)
 collect('tasks','a=$(pidof adbd); cat /proc/$a/io; for t in /proc/$a/task/*; do echo "$t"; cat "$t/stack" | head -8;done; ls -l /proc/$a/fd | grep -E "usb-ffs|tbtransfer"; cat /sys/class/udc/*/device/power/runtime_status')
 collect('kernel','dmesg |grep -Ei "dwc3|a600000|usb.*(reset|error|fail)|smmu.*fault|gadget.*err|oom-kill" |grep -v "avc:" |tail -22')
def trace_end():
 sh("echo 0 > "+fs+"/tracing_on")
 trace=sh("cat "+fs+"/trace",sec=38)
 (root/"trace.txt").write_text(trace+"\n",encoding='utf8')
 collect("trace-stats","cat "+fs+"/per_cpu/cpu*/stats")
def transfer(direction,argv,stream):
 start=time.perf_counter()
 maxgap=0
 record(direction+'-start',start)
 p=sp.Popen(argv,stdout=stream,stderr=sp.PIPE)
 end=start+max(24,n/8e6)
 prev=-1
 stamp=start
 try:
  while p.poll() is None:
   try:p.wait(timeout=.62)
   except sp.TimeoutExpired:
    s=sh("cat /proc/uptime; grep dwc3 /proc/interrupts; cat /sys/class/udc/*/state;cat /sys/class/backlight/panel0-backlight/bl_power;cat /sys/class/power_supply/mm8013/temp")
    val=os.fstat(stream.fileno()).st_size
    record('sample',[direction,val,s.splitlines()[0].split()[0],s.splitlines()[1].split()[1],s.splitlines()[2]])
    assert s.splitlines()[2]=='configured' and s.splitlines()[3]=={'on':'0','off':'4'}[screen] and int(s.splitlines()[4])<355
    now=time.perf_counter()
    if val!=prev:
      maxgap=max(maxgap,now-stamp)
      prev=val; stamp=now
    if now-stamp>5:
     record('no-progress',[direction,val]);snapstall();raise TimeoutError('no progress')
    if now>=end:raise TimeoutError((direction,prev))
  msg=p.communicate(timeout=4)[1].decode(errors='replace').strip()
  dt=time.perf_counter()-start
  record('longest-progress-sample-window-s',round(max(maxgap,time.perf_counter()-stamp),4))
  record(direction+'-finish',[p.returncode,dt,round(n/1e6/dt,2),msg[-150:]])
  if p.returncode:raise RuntimeError((p.returncode,msg))
 finally:
  if p.poll() is None:
   p.kill()
   p.wait(timeout=5)
   record('host-cancel',direction)
snapshot("before")
tmp=sh('mktemp -d /dev/tbtransfer.XXXXXXXX')
assert re.fullmatch('/dev/tbtransfer[.][a-zA-Z0-9]{8}',tmp)
dst=tmp+'/input.bin'
record('scratch',tmp)
try:
 sh('chown shell:shell '+tmp)
 sh('mkdir '+fs)
 try:
  sh('dd if=/dev/urandom of='+dst+' bs=1048576 count=1024 && chown shell:shell '+dst,sec=35)
  assert int(sh("stat -c %s "+dst))==n
  expected=sh('sha256sum '+dst,sec=25).split()[0]
  record('input',[n,expected])
  assert sh(key,usb)==ident
  assert sh('cat /sys/class/backlight/panel0-backlight/bl_power')=={'on':'0','off':'4'}[screen]
  sh(control)
  etw(['create','trace',name,'-o',str(root/'usb.etl'),'-f','bincirc','-max','128','-bs','128','-nb','8','32','-pf','headers.txt','-ets'])
  try:
   collect('idle',ep)
   with tempfile.TemporaryFile(dir=root) as output:
    transfer('read',usb+['exec-out','cat '+dst],output)
    assert os.fstat(output.fileno()).st_size==n
    output.seek(0)
    assert hashlib.file_digest(output,'sha256').hexdigest()==expected
    record('both-sha',expected)
   assert sh(key)==ident
   assert obs.identity(obs.SERIAL)==identity
   assert sh('cat /sys/class/backlight/panel0-backlight/bl_power')=={'on':'0','off':'4'}[screen]
  finally:
   etw(['stop',name,'-ets'])
   trace_end()
 finally:
  sh('echo 0 > '+fs+'/tracing_on; echo 0 > '+fs+'/events/enable; rmdir '+fs)
finally:
 sh('if test -f '+dst+'; then rm '+dst+'; fi; rmdir '+tmp)
 snapshot('after')
record('verified',n)
