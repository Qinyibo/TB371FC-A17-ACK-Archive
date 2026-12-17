import subprocess as sp
import time
import sys
from pathlib import Path
adb = 'D:/capture/TB371FC-JELLY-FIX/android-sdk/platform-tools/adb.exe'
sn='TB371FC-UNIT-A'
root=Path(__file__).resolve().parent
def run(*args, timeout=10):
    return sp.check_output([adb, '-s',sn,*args],timeout=timeout).decode(errors="replace").replace("\r","").strip()
def mode():
    result=sp.check_output([adb,'devices','-l'],timeout=5).decode()
    print(result,flush=True)
    matches=[r.split()[1] for r in result.splitlines() if r.startswith(sn+' ')]
    if len(matches)!=1: raise SystemExit("USB missing")
    return matches[0]
def battery(expected,write=False):
    if mode()!=expected: raise SystemExit("mode mismatch")
    if expected=='recovery':
        ps='bms'
        driver='test "$(cat /sys/bus/i2c/devices/1-0055/name)" = mm8013c06; test "$(readlink -f /sys/class/power_supply/bms)" = "$(readlink -f /sys/bus/i2c/devices/1-0055/power_supply/bms)"'
    else:
        ps='mm8013'
        driver='test -d /sys/class/power_supply/mm8013'
    raw=run('shell', 'set -eu;test "$(getprop ro.serialno)" = TB371FC-UNIT-A;test "$(getprop ro.boot.slot_suffix)" = _a;'+driver+';cd /sys/class/power_supply/'+ps+';cat capacity voltage_now current_now')
    soc,uv,ua=map(int,raw.split())
    print(time.strftime('%F %T'),expected,soc,uv,ua,flush=True)
    if uv<3550000 or (write and (soc<5)):
        raise SystemExit('HOLD: MM8013 power gate')
    return soc,uv,ua
if __name__=='__main__':
    to=sys.argv[1]
    if to not in ('device','recovery'):raise ValueError(to)
    battery('recovery' if to=='device' else 'device',True)
    t=time.monotonic()
    print(run('reboot',*(['recovery'] if to=='recovery' else [])),flush=True)
    try:
        run('wait-for-'+to,timeout=90-(time.monotonic()-t))
    except sp.TimeoutExpired:
        print("90s expired, inspect enumeration",flush=True)
        mode()
        raise
    battery(to)
