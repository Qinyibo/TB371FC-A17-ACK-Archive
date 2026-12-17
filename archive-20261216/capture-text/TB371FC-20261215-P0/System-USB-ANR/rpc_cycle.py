import subprocess as sp,re
ad='D:/TB371FC/platform-tools/adb.exe'
d=sp.check_output([ad,'-s','TB371FC-UNIT-A','shell','ip -o -4 addr show wlan0; su 0 dumpsys adb | grep tls_port'],text=True)
ip=re.search(r'\binet ([0-9.]+)/',d)[1]+':'+re.search(r'tls_port=(\d+)',d)[1]
assert not ip.endswith(':0')
assert re.fullmatch(r'(?:192\.168\.|10\.)[\d.]+:\d+',ip)
import shlex,sys,hashlib
from pathlib import Path
usb=[ad,'-s','TB371FC-UNIT-A']
tls=[ad,'-s',ip]
control=tls
conn=sp.run([ad,'connect',ip],capture_output=True,text=True,timeout=10)
print(conn.returncode,conn.stdout.replace(ip,'tablet').strip())
def sh(cmd,link=None,timeout=12):
 if link is None:link=control
 r=sp.run(link+['shell','-T','su 0 sh -c '+shlex.quote('set -eu; set -o pipefail; '+cmd)],capture_output=True,text=True,timeout=timeout)
 if r.returncode:raise RuntimeError(str(r.returncode)+': '+(r.stdout[-290:]+r.stderr[-290:]).replace(ip,'tablet'))
 return r.stdout.strip()
mode=sys.argv[1]
tag=sys.argv[2]
assert mode in ('timer','cycle') and re.fullmatch('[a-z0-9]+',tag)
assert not Path(tag+'-trace.txt').exists()
key='getprop ro.serialno; cat /proc/sys/kernel/random/boot_id; pidof system_server; pidof adbd'
state=sh(key)
assert state==sh(key,usb) and state.startswith('TB371FC-UNIT-A')
assert sh('cat /sys/class/udc/a600000.usb/state')=='configured'
assert sh('getprop sys.usb.state')=='adb'
assert sh('cat /sys/class/rtc/rtc0/device/power/wakeup')=='enabled'
assert sh('cat /sys/class/power_supply/mm8013/capacity').isdigit() and int(sh('cat /sys/class/power_supply/mm8013/capacity'))>=20
rpc=sh('pidof hexagonrpcd')
assert rpc.isdigit() and sh('cat /proc/'+rpc+'/wchan')=='fastrpc_internal_invoke'
tmp=sh('mktemp -d /dev/diag.XXXXXXXX')
assert re.fullmatch('/dev/diag[.][a-zA-Z0-9]{8}',tmp)
print('RAM',tmp,'pid',rpc,flush=True)
sh('chown shell:shell '+tmp)
sp.run(usb+['push','link-cycle',tmp+'/'],check=True,timeout=10)
path=tmp+'/link-cycle'
assert sh('sha256sum '+path).split()[0]==hashlib.sha256(Path('link-cycle').read_bytes()).hexdigest()
sh('chmod 700 '+path)
trace='/sys/kernel/tracing'
inst=trace+'/instances/tb_link'
group='tb_link'
sh('test ! -e '+inst+'; test ! -e '+trace+'/events/'+group+'; mkdir '+inst)
def record(suffix,data):
 Path(tag+'-'+suffix+'.txt').write_text(data+'\n')
def summary():
 return sh('cat /proc/uptime; pidof system_server; pidof adbd; pidof hexagonrpcd; cat /sys/class/remoteproc/remoteproc*/state; cat /sys/power/suspend_stats/{success,fail,failed_freeze}; cat /sys/class/udc/a600000.usb/state; cat /sys/class/backlight/panel0-backlight/bl_power; cat /sys/class/power_supply/mm8013/{capacity,voltage_now,temp}')
try:
 code=f"""cd {inst}
echo 0 > tracing_on
echo boot > trace_clock
echo 128 > buffer_size_kb
echo 'p:tb_link/invoke fastrpc:fastrpc_internal_invoke kernel=%x1:u32 handle=%x2:u32 sc=%x3:x32' >> {trace}/kprobe_events
echo 'p:tb_link/send rpmsg_send' >> {trace}/kprobe_events
echo 'common_pid == {rpc}' > events/tb_link/filter
echo 1 > events/tb_link/enable
for e in sys_enter sys_exit; do
 echo 'common_pid == {rpc} && id == 29' > events/raw_syscalls/$e/filter
 echo 1 > events/raw_syscalls/$e/enable
done
echo 1 > events/power/suspend_resume/enable
echo 1 > events/power/wakeup_source_activate/enable
echo 1 > events/power/wakeup_source_deactivate/enable
echo 'prev_pid == {rpc} || next_pid == {rpc}' > events/sched/sched_switch/filter
echo 1 > events/sched/sched_switch/enable
echo 1 > tracing_on"""
 sh(code)
 record('pre',summary())
 if mode=='cycle':
  assert sh('cat /sys/class/backlight/panel0-backlight/bl_power')=='4'
  assert sh('cat /sys/class/udc/a600000.usb/state')=='configured'
 if mode=='timer':
  print(sh(path+' timer'))
 else:
  gone=sp.Popen(usb+['wait-for-disconnect'])
  task=sp.Popen(tls+['shell','-T','su 0 sh -c '+shlex.quote(path+' cycle')],stdout=sp.PIPE,stderr=sp.PIPE,text=True)
  gone_rc=gone.wait(timeout=12)
  assert gone_rc==0
  control=usb
  sp.run(usb+['wait-for-device'],timeout=45,check=True)
  assert sh(key)==state
  try:
   out,err=task.communicate(timeout=4)
  except sp.TimeoutExpired:
   task.kill()
   out,err=task.communicate()
   print('TLS did not close after wired reconnect')
  print('TLS exit',task.returncode,(out+err).replace(ip,'tablet'))
  assert sh('cat /sys/class/udc/a600000.usb/state')=='configured'
finally:
 sh('echo 0 > '+inst+'/tracing_on')
 record('trace',sh('cat '+inst+'/trace'))
 sh(f"""cd {trace}
echo 0 > {inst}/events/enable
rmdir {inst}
for ev in invoke send; do
 if test -e events/{group}/$ev; then echo "-:{group}/$ev" >> kprobe_events; fi
done
test ! -e events/{group}
rm {path}
rmdir {tmp}""")
record('post',summary())
print('post',summary().replace('\n',' '),flush=True)

assert sh('pidof hexagonrpcd')==rpc
t=Path(tag+'-trace.txt').read_text()
pre=Path(tag+'-pre.txt').read_text().splitlines()
post=Path(tag+'-post.txt').read_text().splitlines()
stat=lambda v:v[-8:-5]
print('stats',stat(pre),stat(post))
assert pre[1:-8]==post[1:-8] and int(post[-8])==int(pre[-8])+1 and post[-7:-5]==pre[-7:-5]
assert 'machine_suspend' in t and 'NR 29 = -512' not in t
print('cycle verified',tag)
