from gate2 import run,battery,root
import hashlib, re, sys
d=root/"m4-camera"
def shell(s):
    ans=run("shell","set -eu;set -o pipefail;"+s,timeout=22)
    print(ans,flush=True)
    return ans
def need(ok):
    if not ok: raise RuntimeError("M4 rear gate")
soc,uv,_=battery("device")
need(soc>=25 and uv>=3650000)
need(shell("cat /proc/sys/kernel/random/boot_id;getprop sys.boot_completed;getprop ro.boot.slot_suffix;bootctl is-slot-marked-successful 0").split()==["4fd88d51-1fba-4d02-981f-9ad6d21402dd","1","_a","1"])
need(shell("sha256sum /vendor/lib/modules/s5k4h7.ko").split()[0]=="2b2b43d336679f0765304aa3a083509b90ed7612ea12a472af088bffaf3222df")
st=shell("mktemp -d /dev/camtest.XXXXXXXX")
need(re.fullmatch(r"/dev/camtest\.[A-Za-z0-9]{8}",st))
files={}
for row in (d/"modules.sha256").read_text().splitlines():
    h,f=row.split()
    need(hashlib.sha256((d/f).read_bytes()).hexdigest()==h)
    print(run("push",str(d/f),st+"/"))
    need(shell("sha256sum "+st+"/"+f).split()[0]==h)
    files[f]=st+"/"+f
(d/"st").open("x").write(st)
for f,node in [("camcc-sm8250.ko","camcc_sm8250"),("i2c-qcom-cci.ko","i2c_qcom_cci")]:
    shell("insmod "+files[f]+";test -d /sys/module/"+node+";ls /sys/module/"+node+"/drivers")
shell("ls -ld /sys/bus/platform/devices/ac4f000.cci/driver;ls /sys/bus/i2c/devices/*-0010/name")
shell("insmod /vendor/lib/modules/s5k4h7.ko;ls -l /sys/bus/i2c/drivers/s5k4h7;cat /sys/bus/i2c/drivers/s5k4h7/*-0010/name")
