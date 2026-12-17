from gate2 import run,root,battery
import re,hashlib
d=root/'m4-camera'
battery("device")
def sh(s):
    return run("shell","set -eo pipefail;"+s,timeout=18)
if sh("getprop sys.boot_completed;bootctl is-slot-marked-successful 0;am get-started-user-state 0").split()!=["1","1","RUNNING_UNLOCKED"]:
    raise RuntimeError("A not fully booted")
meta=sh("cat /proc/sys/kernel/random/boot_id /proc/uptime;getprop ro.boottime.init.mount_all.early;getprop init.svc_debug_pid.vendor.tb371fc_codec2;cat /sys/class/video4linux/video0/name;cat /sys/bus/i2c/drivers/s5k4h7/*-0010/name;cat /sys/class/video4linux/v4l-subdev*/name|grep s5k;readlink -f /sys/bus/platform/devices/ac6a000.camss/driver;cat /proc/modules |grep -E '^(camcc_sm8250|i2c_qcom_cci|s5k4h7|qcom_camss|videobuf2_dma_sg) ';ls /dev/media*;cd /vendor/lib/modules && sha256sum camcc-sm8250.ko i2c-qcom-cci.ko qcom-camss.ko s5k4h7.ko videobuf2-dma-sg.ko")
(d/"c206-live.log").open("x").write(meta)
print(meta)
if "s5k4h7 " not in meta or "qcom-venus-decoder" not in meta or "/dev/media0" not in meta:raise RuntimeError("camera graph")
for h in (d/"build1.log").read_text().splitlines()[-5:]:
    if h not in meta:raise RuntimeError(h)
p=sh("mktemp -d /dev/verify.XXXXXXXX")
if not re.fullmatch("/dev/verify[.][A-Za-z0-9]{8}",p):raise RuntimeError(p)
run("push",str(d/"rear-probe"),p+"/")
if sh("sha256sum "+p+"/rear-probe").split()[0]!=hashlib.sha256((d/"rear-probe").read_bytes()).hexdigest():raise ValueError(p)
s=sh("cd "+p+";chmod 0700 rear-probe;./rear-probe /dev/media0 msm_vfe0_video0")
(d/"c206-raw.log").open("x").write(s)
print(s[-330:])
if s.count("bytes=9987840")!=3 or not s.endswith("REAR_3_RAW10_FRAMES_OK 3264x2448"):raise RuntimeError("frames")
sh("rm "+p+"/rear-probe;rmdir "+p)
