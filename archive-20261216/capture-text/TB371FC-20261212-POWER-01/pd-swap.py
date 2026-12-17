from gate2 import root,battery,adb,run,sn
import hashlib,subprocess as sp,sys
d=root/'pd2'
wifi='<LAN-IP>:39557'
boot='94254ec6-b6b8-4f94-a2ad-d255fabe4145'
ids={'before':'d9dce7e2d3d4e2832d50b944e4179ce037036974','fixed':'899f996d24c7290a2c945f3f6be0a3db0a6e5818','restore06':'26f9eff99d764956ac2539d33379dfe73cde5914'}
target={'before':'fixed','fixed':'restore06','restore06':'before'}[sys.argv[1]]
def cmd(s):
    return sp.check_output([adb,'-s',wifi,'shell',s],timeout=15,text=True).strip()
def check(ok,msg):
    if not ok:raise SystemExit(msg)
def module_id():
    return ''.join(cmd('od -An -tx1 /sys/module/qcom_pmic_tcpm/notes/.note.gnu.build-id').split())[-40:]
reg="dd if=/sys/kernel/debug/regmap/0-02/registers bs=9 skip=5456 count=1"
def guard():
    battery('device',True)
    check(cmd("getprop ro.serialno;cat /proc/sys/kernel/random/boot_id").split()==[sn,boot],"wireless mismatch")
    check(module_id()==ids[sys.argv[1]],"wrong module")
    check(cmd(reg)==('1550: 07' if sys.argv[1]=='fixed' else '1550: 06'),'exit state mismatch')
    check(cmd("cat /sys/module/qcom_pmic_tcpm/refcnt /sys/class/typec/port0/power_role /sys/class/power_supply/pm8150b-usb-observed/online").split()==['0','[sink]','1'],'not idle sink')
    if sys.argv[1]=='before':
        check(cmd("awk '/sig-tx$/ {print $2}' /proc/interrupts")=='2720','new reset')
paths={}
for line in (d/'runtime.sha256').read_text().splitlines():
    h,n=line.split()
    check(hashlib.sha256((d/n).read_bytes()).hexdigest()==h,'wrong '+n)
    if not n.endswith('.ko'):continue
    name=n.split('-')[-1][:-3] if '-' in n else 'fixed'
    paths[name]='/dev/tb-pd2-'+n
guard()
(d/(sys.argv[1]+'-state.txt')).open('x').write(cmd('cat /proc/uptime /sys/class/power_supply/*/uevent;cat /proc/interrupts |grep -E "sig-tx|vbus-change";'+reg)+'\n')
for name,path in paths.items():
    guard()
    local=d/path.removeprefix('/dev/tb-pd2-')
    if sys.argv[1]=='before':
        check(cmd('test ! -e '+path+' && echo free')=='free','existing')
        print(run('push',str(local),path))
    check(cmd('sha256sum '+path).split()[0]==hashlib.sha256(local.read_bytes()).hexdigest(),'RAM mismatch')
guard()
print('applying',target,flush=True)
op="""set -eu
cd /sys/class/power_supply/mm8013
test "$(cat capacity)" -ge 5
test "$(cat voltage_now)" -ge 3550000
test "$(cat /sys/module/qcom_pmic_tcpm/refcnt)" = 0
rmmod qcom_pmic_tcpm
test "$(cat capacity)" -ge 5
test "$(cat voltage_now)" -ge 3550000
if ! insmod %s; then
    echo "insmod failed, reverting the module" >&2
    insmod %s
    exit 1
fi
test -L /sys/bus/platform/drivers/qcom,pmic-typec/c440000.spmi:pmic@2:typec@1500
cat /proc/uptime
"""%(paths[target],paths[sys.argv[1]])
print(cmd(op))
check(module_id()==ids[target],'wrong result')
value=cmd(reg)
print(value,module_id())
check(value==('1550: 07' if target=='fixed' else '1550: 06'),'unexpected register')

