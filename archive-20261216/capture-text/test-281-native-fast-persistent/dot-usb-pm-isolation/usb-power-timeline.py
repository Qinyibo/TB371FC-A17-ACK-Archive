from pathlib import Path
from datetime import datetime
import re,json
p=Path(__file__).resolve().parent
runs=['dot-repeat-2','dot-runtime-smoke-4','dot-brightness-roundtrip-5','dot-adsp-probe-6','dot-adsp-nativefw-7']
out={}
def read(j):
    for line in j.read_text(encoding='utf8',errors='replace').splitlines():
        try: yield json.loads(line)
        except json.JSONDecodeError: continue
def t(x):return datetime.fromisoformat(x['utc']).timestamp()
for r in runs:
    base=p.parent/r
    capture=list(read(base/'normal-0/events.jsonl'))
    android=list(read(base/'adb-live.jsonl'))
    text=(base/'normal-0/cdc.log').read_text(encoding='utf8',errors='replace')
    panel=[float(m) for m in re.findall(r'(?m)^\[\s*([0-9.]+)\].*panel_disabling: suspending touch',text)]
    disconnect=next((e for e in capture if e['event']=='cdc-disconnected'),None)
    request=next((e for e in android if e['event']=='requested-fastboot'),None)
    fh=next((e for e in capture if e['event']=='device-final'),None)
    probes=[]
    if disconnect:
        for e in capture:
            if e['event']!='ufs-probe' or t(e)>t(disconnect):
                continue
            m=re.match(r'\[\s*([0-9.]+)\]',e['line'])
            if m: probes.append((t(e),float(m[1])))
    est=None
    if probes and disconnect:
        when,uptime=probes[-1]
        est=round(uptime+t(disconnect)-when,3)
    out[r]={"panel_disable_uptime_s":panel,"adb_reboot_rc":request['code'] if request else None,
            "delta_reboot_to_usb loss_s":round(t(disconnect)-t(request),3) if request and disconnect else None,
            "cdc_disconnect_host":disconnect['utc'] if disconnect else None,
            "fastboot_ram_readout":bool(fh),"estimated_kernel_uptime_at_disconnect":est,
            "last_panel_to_disconnect_est_s":round(est-panel[-1],3) if est and panel else None,
            "explicit_system_suspend_marker":bool(re.search(r'PM: suspend entry|suspend entry \(s2idle\)',text))}
(p/'usb-power-timeline.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print(json.dumps(out,indent=2))
