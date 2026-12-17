from gate2 import run,root
import runpy,subprocess as sp
h=runpy.run_path('m1-kernel-gate.py')
dst=root/'m2-baseline-01/services/ion-live'
h['check_file'](root/'m3-memory/boot-ion01.img',40935424,'f6cedb8b3e2318d9cdccf7fbbb1528a0c65948eccef68a1e3fc0efafe5fc2493','by-name/boot_a')
h['check_power']()
info=run("shell","""set -eu
set -o pipefail
cat /proc/sys/kernel/random/boot_id /proc/uptime
getprop sys.boot_completed
am get-started-user-state 0
bootctl is-slot-marked-successful 0
getprop ro.boottime.init.mount_all.early
getprop init.svc.cpustatsd
getprop init.svc.time_daemon
getprop init.svc.vendor.capabilityconfigstore
getprop init.svc.vndservicemanager
cat /sys/module/tb371fc_smb1396_pps/parameters/enable /sys/class/power_supply/smb1396-cp/online
ls -lZ /dev/ion /dev/qseecom /dev/dma_heap/system /dev/video0
od -An -tx1 /sys/module/tb371fc_qseecom_compat/notes/.note.gnu.build-id
getprop |grep restarting
getprop ro.boottime.init.modules
cat /proc/swaps
logcat -b events -d -v monotonic -s wm_boot_animation_done:I
""")
print(info)
(dst/'post.txt').open('x').write(info+'\n')
sha=sp.check_output([h['adb'],'-s','TB371FC-UNIT-A','exec-out','cat','/sys/module/tb371fc_qseecom_compat/notes/.note.gnu.build-id'],timeout=6)
h['require'](len(sha)==36 and sha[16:].hex()=='301ca2fd5cd90b3358d332f903f7bf9d07f6987f','wrong loaded driver')
