"""Bounded, read-only PD and USB kernel event capture on the paired station."""
from pathlib import Path
import datetime as dt
import shlex, subprocess as sp
import wireless_events as adb
devs=adb.devices()
ep=adb.endpoints(adb.call('mdns','services'))
if ep is None:raise RuntimeError("No pinned TLS service")
guid,addr=ep
link=next((s for s in devs if s==addr or s.split('.')[0]==guid),None)
if not link:raise RuntimeError("No active TLS transport")
target=adb.verify(link,adb.identity(adb.SERIAL) if adb.SERIAL in devs else None)
name=dt.datetime.now(dt.timezone.utc).strftime('dock-%Y%m%dT%H%M%SZ.log')
print("TLS active",name,flush=True)
cmd="""set -o pipefail; cat /proc/uptime; timeout 180 dmesg -W | awk '/(qcom,pmic-typec|pm8150b|ps5169 |dwc3 a600000.usb|typec port0|qcom-venus aa00000|tcpm |qcom-qmp-combo|msm_dp |a600000.usb:|DWC3 )/ && !/adbd|service requested|avc:|audit:|serial|cookie/ {print substr($0,1,192);fflush()}'"""
with (Path(__file__).parent/'typec'/name).open('xb') as out:
 r=sp.run([adb.ADB,'-s',link,'shell','-T','su 0 sh -c '+shlex.quote(cmd)],stdout=out,stderr=sp.PIPE,timeout=190)
print("capture status",r.returncode,flush=True)
if r.returncode not in (0,124): raise RuntimeError("Kernel stream stopped or USB changed")
if adb.identity(link)!=target: raise RuntimeError("Session changed")
