from gate2 import run,root,battery
import re,sys
d=root/'boot-control'/sys.argv[1]
d.mkdir()
battery('device')
def save(name,cmd):
    x=run('shell','set -eu;set -o pipefail;'+cmd,timeout=24)
    (d/name).write_text(x+'\n',encoding='utf8')
    print(x[:1200])
    return x
head=save('system','cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop sys.boot_completed;am get-started-user-state 0;getprop ro.boottime.init.mount_all.early;getprop ro.boottime.init.mount_all.late;getprop ro.boot.slot_suffix;bootctl is-slot-marked-successful 0;ls -ld /dev/block/bootdevice')
mnt=save('mountinfo','cat /proc/1/mountinfo |grep -E " /(mnt/vendor/persist|vendor/firmware_mnt|vendor/dsp|vendor/bt_firmware) "')
s=save('hal','dumpsys sensorservice | grep "h/w sensors";dumpsys bluetooth_manager |sed -n "/^  State: /p";cmd wifi status | sed -n "1p";getprop init.svc.vendor.tb371fc-bluetooth;cat /proc/asound/pcm;service list|grep -E "audio.core.IModule/default|media.audio_flinger|media.audio_policy";dumpsys media.camera|grep "Number of camera devices"')
print('WLAN IPv4 configured:',bool(run('shell','ip -4 -o addr show wlan0')))
assert run('shell','cat /proc/sys/kernel/random/boot_id')==head.splitlines()[0]
if sys.argv[2]=='post':
    assert head.splitlines()[2:4]==['1','RUNNING_UNLOCKED'] and int(head.splitlines()[4])<1000
    assert len(mnt.splitlines())==4
    for mount,dev,fs in [('mnt/vendor/persist','sda2','ext4'),('vendor/dsp','sde9','ext4'),('vendor/firmware_mnt','sde4','vfat'),('vendor/bt_firmware','sde5','vfat')]:
        row,=[x for x in mnt.splitlines() if x.split()[4]=='/'+mount]
        assert 'ro' in row.split()[5].split(',') and ' - '+fs+' ' in row
        assert run('shell','readlink -f '+row.split(' - ')[1].split()[1])=='/dev/block/'+dev
    assert 'Total 41 h/w sensors' in s and re.search('State: +ON',s)
    assert all(w in s for w in ['Wifi is enabled','00-00:','00-02:','audio.core.IModule/default'])
