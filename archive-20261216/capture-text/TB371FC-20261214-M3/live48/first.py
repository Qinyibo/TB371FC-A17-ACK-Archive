from paths import fast,run,device,b23,v23
import re,time,sys
from pathlib import Path
Path(__file__).read_text(encoding='ascii')
op,=sys.argv[1:]
if op=='boot':
    state=fast('getvar','all')
    for key,value in {'serialno':'TB371FC-UNIT-A','product':'spinel','current-slot':'a','unlocked':'yes','is-userspace':'no','slot-unbootable:a':'no','slot-successful:a':'no','slot-retry-count:a':'7','battery-soc-ok':'yes'}.items():
        lst=re.findall(r'^(?:\(bootloader\) )?'+re.escape(key)+r':\s*(\S+)',state,re.M)
        if lst!=[value]:raise SystemExit((key,lst))
    uv=int(re.search(r'battery-voltage:\s*(\d+)',state).group(1))
    if uv<3650:raise SystemExit(uv)
    start=time.monotonic()
    print(fast('reboot'),flush=True)
    run('wait-for-device',timeout=90-(time.monotonic()-start))
    print('attached',time.monotonic()-start,run('shell','getprop ro.serialno;getprop ro.boot.slot_suffix;cat /proc/sys/kernel/random/boot_id /proc/uptime'))
elif op=='verify':
    device(b23,v23)
else:raise SystemExit('invalid op')
print('DONE-48',op)
