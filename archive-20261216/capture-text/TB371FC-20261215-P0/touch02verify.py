from p01device import *
from r2threads import save
import collections as co
def saveinfo(f,x):
 print(f,str(x)[:490]);log('touch02accepted.jsonl',[f,x])
info=sh('getprop sys.boot_completed;getprop ro.boot.slot_suffix;su 0 bootctl is-slot-marked-successful 0; getprop ro.product.board; getenforce; cat /proc/uptime')
saveinfo('system',info)
check(info.split()[:4]==['1','_a','1','spinel'],'boot')
x=save('touch02late')
check(all(t['cpuset']=='/display' and t['affinity']=='4-7' for t in x),'affinity')
saveinfo('threads',dict(co.Counter(t['pid'] for t in x)))
sf=display()
saveinfo('display',[sf[:5],sum('360287970189639681' in s for s in sf),[s for s in sf if 'commit frames' in s]])
check(sum('360287970189639681' in s for s in sf)>0 and sum('8500000 ns' in s for s in sf)==3,'SF')
saveinfo('props',sh('getprop |grep -E "debug.sf.*duration|ro.hwui.use_vulkan|vendor.minigbm";cat /dev/cpuset/{display,system-background,restricted}/cpus;ls -lZ /dev/cpuctl/top-app/cpu.uclamp.min /vendor/etc/task_profiles.json;sha256sum /vendor/bin/hw/android.hardware.power-service.tb371fc /vendor/etc/powerhint.json;getprop init.svc.vendor.power-aidl'))
check(sh('getprop vendor.minigbm.debug')=='','compression')
saveinfo('hal',sh('service list |grep -E "android.hardware.biometrics.fingerprint.IFingerprint/default|android.hardware.power.IPower/default"; dumpsys fingerprint |grep -E "Dumping for sensorId|HAL deaths since last reboot|Current operation:"'))
w=sh('cmd wifi status')
freq=int(re.search('Frequency: (\\d+)',w)[1])
check('Wifi is connected' in w and 'COMPLETED' in w and 5000<freq<6000,'5GHz')
saveinfo('Wi-Fi',[freq,sh('ping -I wlan0 -c 3 -W 2 223.5.5.5 |tail -2')])
saveinfo('battery',snap())
s=root('dmesg')
sel=[l for l in s.splitlines() if 'denied' in l and re.search('hal_power_default|/dev/cpuset/display|task_profiles.json|uclamp|TB371FCDisplay',l)]
saveinfo('avc',sel)
errors=sh('logcat -b all -d -s libprocessgroup libperfmgr TB371FC-Power')
saveinfo('power logs',[l for l in errors.splitlines() if re.search('failed|denied|uclamp|display|error',l,re.I)][-18:])
saveinfo('live_vendor',root('head -c 109252608 /dev/block/mapper/vendor_a |sha256sum'))
