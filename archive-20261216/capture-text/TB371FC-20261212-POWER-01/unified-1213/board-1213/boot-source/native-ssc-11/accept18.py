from pathlib import Path
import sys,hashlib,subprocess,datetime
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
from gate2 import run,battery
s=run("shell","cat /proc/sys/kernel/random/boot_id")
if len(s)!=36: raise SystemExit('boot id')
log=Path('pas18-'+s+'.txt')
data={}
with log.open('x',encoding='utf8') as f:
    def sample(k,cmd):
        v=run('shell',cmd,timeout=18)
        data[k]=v
        print(k, v, file=f,flush=True)
        return v
    print(datetime.datetime.now().isoformat(),s,file=f)
    sample('state','getprop sys.boot_completed;getprop init.svc.bootanim;getprop sys.use_memfd;getprop dalvik.vm.heapsize;getprop ro.zygote;getprop ro.boot.slot_suffix;bootctl is-slot-marked-successful 0')
    sample('user','dumpsys activity users|grep "User #0"')
    sample('screen','logcat -b events -d |grep -E "boot_progress_enable_screen|boot_progress_system_run" |tail -4')
    sample('pid','pidof system_server')
    sample('audio','cat /proc/asound/pcm')
    sample('services','getprop init.svc.audioserver; getprop init.svc.vendor.audio-hal-aidl;getprop init.svc.vendor.audio-effect-hal-aidl;getprop init.svc.cpustatsd')
    sample('dsp','for r in /sys/class/remoteproc/remoteproc*; do echo $(cat "$r/name") $(cat "$r/state");done')
    sample('firmware','dmesg|grep -Ei "qcom_q6v5_pas|remoteproc.*(adsp|slpi)|TB371FC_QS_CARD|QS_INDEX_OK|adsp\\.b[0-9]+|pstore: Registered|ramoops: using" |cut -c1-220')
    sample('errors','dmesg|awk "/(adsp|slpi)\\.b[0-9]+.*-2([^0-9]|$)|((sound|card|DAI|asoc|audio).*-517)|((modem|firmware_mnt).*(EBUSY|busy))/"')
    sample('sensors','dumpsys -t 6 sensorservice|grep "h/w sensors"')
    sample('bt','dumpsys -t 5 bluetooth_manager|grep -E "^  State:|crashed"')
    sample('wifi','cmd wifi status|grep -oE "Wifi is enabled|Wifi is connected|Supplicant state: [A-Z_]+"')
    sample('ping','ping -c 3 -W 2 223.5.5.5|tail -2')
    sample('mounts','mount|grep -E " /vendor/firmware_mnt | /postinstall " |cut -c1-133')
    sample('old','getprop|awk "/init.svc.*(per_mgr|per_proxy|wifidisplayhalservice|perf-hal-2-2|qteeconnector-hal-1-0|wfdvndservice|hwdiag)|restarting/"')
    sample('modules','grep -E "^qcom_q6v5_pas |^qcom_pd_mapper |^tb371fc_firstcard_listen " /proc/modules|cut -d" " -f1')
    sample('end','cat /proc/sys/kernel/random/boot_id /proc/uptime;pidof system_server')
    sample('battery','cat /sys/class/power_supply/mm8013/{capacity,voltage_now,current_now}')
    checks={
         'state':data['state'].split()==['1','stopped','true','768m','zygote64','_a','1'],
         'user':'RUNNING_UNLOCKED' in data['user'],
         'pid':data['end'].split()[0]==s and data['pid']==data['end'].split()[-1],
         'audio':'00-00:' in data['audio'] and '00-02:' in data['audio'],
         'services':data['services'].split()==['running']*4,
         'dsp':all(k+' running' in data['dsp'] for k in ['adsp','slpi']),
         'errors':not data['errors'],
         'amp':all('15-003'+str(i)+': TB371FC_SEQ: QS_INDEX_OK' in data['firmware'] for i in range(4,8)),
         'sensors':'41 h/w sensors, 41 running' in data['sensors'],
         'bt':' ON' in data['bt'] and 'crashed 0 times' in data['bt'],
         'wifi':'Wifi is connected' in data['wifi'] and 'COMPLETED' in data['wifi'],
         'ping':'3 received, 0% packet loss' in data['ping'],
         'mounts':data['mounts'].count('/vendor/firmware_mnt')==1 and '/postinstall' not in data['mounts'],
         'old':not data['old'],
         'modules':len(data['modules'].splitlines())==3,
    }
    print(checks,file=f)
print(s,data['state'].split(),data['dsp'],data['sensors'],data['bt'],data['ping'],data['end'])
bad=[k for k,v in checks.items() if not v]
if bad:raise SystemExit('HOLD: '+repr([(k,data.get(k)) for k in bad]))
print('PASS',log)
