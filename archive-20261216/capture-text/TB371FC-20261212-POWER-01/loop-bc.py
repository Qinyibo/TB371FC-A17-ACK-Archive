import subprocess as sp
from gate2 import run,root,adb,sn
from datetime import datetime
d=root/'boot-control'/datetime.now().strftime("loop-%H%M%S")
d.mkdir()
run('wait-for-device',timeout=145)
for label, args in [('kmsg',['shell','dmesg -w']),('logcat',['logcat','-b','all','-v','monotonic','-s','BootControlTB371FC','vold','bootctl','update_verifier','update_engine','AndroidRuntime','Watchdog','ShutdownThread','init','RescueParty','SystemServer','libboot_control_qti','BootControl','BootControlClient'])]:
    file=(d/label).open('xb')
    globals()[label]=sp.Popen([adb,'-s',sn,*args],stdout=file)
print(d,run('shell','cat /proc/uptime;getprop ro.boot.bootreason;ls -l /sys/fs/pstore'))
print(kmsg.wait(timeout=110))
print(logcat.wait(timeout=15))
