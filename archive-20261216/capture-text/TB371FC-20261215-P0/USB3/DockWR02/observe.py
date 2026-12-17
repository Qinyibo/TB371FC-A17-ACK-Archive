import sys
from pathlib import Path
sys.path.insert(0,'../Link01')
import time,threading
import wireless_events as w,shlex
v=w.devices()
e=w.endpoints(w.call('mdns','services'))
if not e:raise RuntimeError('no paired TLS')
guid,addr=e
l=next(k for k in v if k==addr or k.split('.')[0]==guid)
verified=w.verify(l,w.identity(w.SERIAL) if w.SERIAL in v else None)
print('TLS online, cable',w.SERIAL in v)
def read(s):return w.call('-s',l,'shell','-T','su 0 sh -c '+shlex.quote(s),timeout=8)

query="""set -e
cat /proc/uptime
cat /sys/class/typec/port0/{data_role,power_role,orientation,power_operation_mode}
for p in /sys/class/power_supply/tcpm-source-psy-*/{online,voltage_now,current_now};do cat "$p";done
for p in /sys/class/regulator/regulator.*/name; do if grep -qx usb_vbus "$p"; then cat "$(dirname "$p")"/{state,num_users};fi;done
ls /sys/bus/usb/devices |paste -sd , -
ls /sys/bus/typec/devices |paste -sd , -
cat /sys/module/tb371fc_smb1396_pps/parameters/enable"""
start=time.monotonic()
e=threading.Event()
last=None
with open(sys.argv[1]+'.txt','x') as out:
 while time.monotonic()-start<110:
  parts=read(query).splitlines()
  print(' | '.join(parts),file=out,flush=True)
  if last!=parts[1:]:print(' | '.join(parts),flush=True)
  last=parts[1:]
  e.wait(1.4)
print('CLOSE')
