import subprocess as sp, re, time, struct, json, sys
from pathlib import Path

def adb(cmd):
    return sp.run(['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell',cmd],stdout=sp.PIPE,timeout=15,check=True).stdout.decode('utf8','replace').replace('\r','')

def attrs(payload):
    while payload:
        size, typ = struct.unpack_from('<HH',payload)
        if size < 4 or size > len(payload):
            raise ValueError('Invalid netlink attribute length')
        yield typ & 0x3fff, payload[4:size]
        payload = payload[(size+3)&~3:]

def decode(raw):
    for block in re.finditer(r'\[PAYLOAD\] (\d+) octets\n((?:    [0-9a-f]{2} .*\n)+)',raw):
        payload=bytes.fromhex(''.join(x[4:52] for x in block[2].splitlines()))
        if len(payload)!=int(block[1]): raise ValueError('Payload truncated')
        attr=dict(attrs(payload))
        if 47 in attr:
            b=dict(attrs(attr[47]))
            yield b[1].hex(':'),{k:int.from_bytes(v,'little',signed=k==7) for k,v in b.items() if k in (2,3,7,10,13,15)}

def run():
    w=adb('dumpsys wifi')
    saved=re.findall(r'(?m)^\s*0\s+(.+?)\s+wpa2-psk\s*$',adb('cmd wifi list-networks'))
    if not saved: raise RuntimeError('No saved primary network')
    name=saved[0]
    matches=re.findall(r'ssid: "'+re.escape(name)+r'" bssid: ([0-9a-f:]{17}) nid: 0 frequencyMhz: [1-9]',w)
    if not matches: raise RuntimeError('No prior association record')
    target=matches[-1]
    record=dict(boot=adb('cat /proc/sys/kernel/random/boot_id').strip(),pno_unsupported=w.count('PnoScanListener onFailure: reason: -3'),local_disconnects=len(re.findall('reasonCode: 4 locallyGenerated: true',w)),asleep='mWakefulness=Asleep' in adb('dumpsys power'))
    def events(s):
        return [l.strip() for l in s.splitlines() if 'what=CMD_SCAN_RESULTS_AVAILABLE' in l]
    prior=events(adb('dumpsys wifiscanner'))
    start=float(adb('cat /proc/uptime').split()[0])
    record['start_s']=start
    adb('cmd wifi start-scan')
    deadline=time.monotonic()+9
    while True:
        sc=adb('dumpsys wifiscanner')
        complete=events(sc)
        if complete and complete[-1:]!=prior[-1:]: break
        if time.monotonic()>deadline: raise TimeoutError('No scan event')
    record['event']=complete[-1]
    raw=sp.run(['D:/TB371FC/platform-tools/adb.exe','-s','TB371FC-UNIT-A','shell','iw --debug dev wlan0 scan dump'],capture_output=True,check=True,timeout=12).stderr.decode('utf8','replace').replace('\r','')
    rows=dict(decode(raw))
    if not rows or target not in rows: raise RuntimeError('Missing target in netlink dump, rows='+str(len(rows)))
    row=rows[target]
    native=sc.split('Latest native scan results:\n')[1].split('Latest native pno scan results:')[0]
    visible=adb('cmd wifi list-scan-results')
    record.update(freq_MHz=row[2],rssi=row[7]/100,tsf_us=row[3],beacon_tsf_us=row.get(13),age_ms=row[10],boot_ns=row.get(15),n_bss=len(rows),with_boot_ns=sum(15 in b for b in rows.values()),native_age=[x.split()[3] for x in native.splitlines() if target in x],visible=target in visible,connected=target in adb('iw dev wlan0 link'))
    record['end_s']=float(adb('cat /proc/uptime').split()[0])
    record['fresh']=record['boot_ns'] is not None and start*1e9<=record['boot_ns']<=(record['end_s']+.01)*1e9
    record['v4']=bool(adb('ip -4 addr show dev wlan0').find('inet ')>=0)
    record['stale']=sum(b.get(15,0) < start*1e9 for b in rows.values())
    record['stale_visible']=sum(b.get(15,0)<start*1e9 and k in visible for k,b in rows.items())
    record['lower_tsf_new_visible']=sum(b.get(15,0)>=start*1e9 and max(b.get(3,0),b.get(13,0))<start*1e6 and k in visible for k,b in rows.items())
    print(json.dumps(record))
    with Path(sys.argv[1]).open('x',encoding='utf8') as out: json.dump(record,out,indent=2)
run()
