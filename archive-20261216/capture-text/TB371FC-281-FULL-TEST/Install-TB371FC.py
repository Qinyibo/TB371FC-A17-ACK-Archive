#!/usr/bin/env python3
"""Full fresh install candidate. Starts from verified compatible recovery. No super/GPT write."""
from __future__ import annotations
import argparse, hashlib, json, os, re, shlex, shutil, subprocess, sys, time
from pathlib import Path
from datetime import datetime, timezone
BASE=Path(__file__).resolve().parent
LAYOUT='e997550814fc5ecca347a97930d953152a8fa97d8b050411166044008c66c4df'
SUPER=12*1024**3
LOGICAL={'system_a':(9932111872,33554432),'vendor_a':(899739648,11978932224)}
PHYSICAL={'boot_a':100663296,'dtbo_a':25165824,'recovery_a':104857600,'metadata':16777216,'userdata':112170184704}
FILES={'system_a':'system.img','vendor_a':'vendor.img','boot_a':'boot-first-install-a.img','dtbo_a':'dtbo-a.img','metadata':'metadata-empty.ext4','vbmeta_a':'vbmeta-test-a.img'}
REQUIRED=set(FILES.values())|{'boot-normal-a.img'}
HEX=re.compile(r'[0-9a-f]{64}\Z')
def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def load_payloads(base=BASE):
    data={}
    for line in (base/'SHA256SUMS').read_text(encoding='ascii').splitlines():
        h,n=line.split('  ',1)
        if n not in REQUIRED or n in data or not HEX.fullmatch(h): raise ValueError('Malformed package manifest')
        p=base/n
        if p.is_symlink() or not p.is_file() or digest(p)!=h: raise ValueError('Package checksum: '+n)
        data[n]=(p,p.stat().st_size,h)
    if set(data)!=REQUIRED: raise ValueError('Incomplete ZIP')
    sizes={'boot-first-install-a.img':100663296,'boot-normal-a.img':100663296,'dtbo-a.img':25165824,'metadata-empty.ext4':16777216,'vbmeta-test-a.img':4096}
    for n,v in sizes.items():
        if data[n][1]!=v: raise ValueError('Size mismatch: '+n)
    for part,(maximum,_) in LOGICAL.items():
        n=data[FILES[part]][1]
        if not n or n>maximum or n%4096: raise ValueError('Image capacity: '+part)
    return data
class Runner:
    def __init__(self,serial):
        self.serial=serial
        self.adb=shutil.which('adb')
        self.fastboot=shutil.which('fastboot')
        if not self.adb or not self.fastboot: raise RuntimeError('Install Android SDK Platform-Tools (adb and fastboot) in PATH.')
    def cmd(self,argv,limit=30,stdin=None,stdout=None):
        if stdout is None: stdout=subprocess.PIPE
        p=subprocess.run(argv,stdin=stdin,stdout=stdout,stderr=subprocess.PIPE,timeout=limit,check=False)
        err=p.stderr.decode(errors='replace').strip()
        if p.returncode or re.search(r'(?mi)^\s*(?:FAILED|fastboot:\s*error)',err):
            raise RuntimeError(f'{Path(argv[0]).name}: {err or p.returncode}')
        return (p.stdout or b'').decode(errors='replace').strip(),err
    def f(self,*args): return self.cmd([self.fastboot,'-s',self.serial,*args],limit=180)
    def var(self,key):
        a,b=self.f('getvar',key)
        m=re.search(r'(?mi)^\s*(?:\(bootloader\)\s*)?'+re.escape(key)+r':\s*([^\r\n]+)',a+'\n'+b)
        if not m: raise RuntimeError('Unknown fastboot variable: '+key)
        return m[1].strip()
    def bootloader(self):
        listing,_=self.cmd([self.fastboot,'devices'])
        exact=[x.split()[0] for x in listing.splitlines() if len(x.split())>=2 and x.split()[1]=='fastboot']
        if exact!=[self.serial]: raise RuntimeError('Connect only the exact Fastboot serial')
        for k,v in {'product':'spinel','current-slot':'a','unlocked':'yes','is-userspace':'no','snapshot-update-status':'none'}.items():
            if self.var(k).lower()!=v: raise RuntimeError('Fastboot gate: '+k)
        for k in ('boot_a','dtbo_a','recovery_a'):
            if int(self.var('partition-size:'+k),0)!=PHYSICAL[k]: raise RuntimeError('Fastboot size: '+k)
        raw=self.var('battery-voltage').lower().strip()
        if re.fullmatch(r'0x[0-9a-f]+',raw): mv=int(raw,16)
        elif re.fullmatch(r'\d{4}\s*(?:mv)?',raw): mv=int(raw.replace('mv','').strip())
        elif re.fullmatch(r'[3-5]\.\d{1,4}\s*v?',raw): mv=round(float(raw.rstrip('v '))*1000)
        else: raise RuntimeError('Unknown battery voltage format')
        if not 3700<=mv<=5000: raise RuntimeError('Battery power gate')
    def a(self,*args,stdin=None,stdout=None,limit=120):
        return self.cmd([self.adb,'-s',self.serial,*args],stdin=stdin,stdout=stdout,limit=limit)[0]
def script(pre):
    return 'set -eu; set -o pipefail; '+pre
def need(command,value):
    return 'test "$('+command+')" = '+shlex.quote(str(value))+'; '
def rangehash(path,count,offset=0):
    return f'dd if={path} bs=1048576 skip={offset} count={count} iflag=skip_bytes,count_bytes status=none | sha256sum'
def hash_remote(a,path,count,offset=0):
    value=a.a('shell',script(rangehash(path,count,offset)),limit=360).split()[0]
    if not HEX.fullmatch(value): raise RuntimeError('Invalid device hash')
    return value
SUPER_PATH='/dev/block/by-name/super'
def recovery(a,bootid=None):
    pre=need('id -u',0)+need('getprop ro.twrp.version','3.7.1_12-0')+need('getprop ro.boot.serialno',a.serial)+need('getprop ro.boot.slot_suffix','_a')
    pre+="test \"$(getprop ro.product.device | tr '[:upper:]' '[:lower:]')\" = tb371fc; "
    pre+="test \"$(cat /sys/class/power_supply/battery/voltage_now)\" -ge 3700000; "
    pre+='test "$(readlink /proc/1/ns/mnt)" = "$(readlink /proc/self/ns/mnt)"; '
    pre+=need('blockdev --getsize64 '+SUPER_PATH,SUPER)
    if bootid: pre+=need('cat /proc/sys/kernel/random/boot_id',bootid)
    pre+='cat /proc/sys/kernel/random/boot_id'
    value=a.a('shell',script(pre))
    if not re.fullmatch(r'[0-9a-f-]{36}',value): raise RuntimeError('Unknown recovery boot ID')
    if hash_remote(a,SUPER_PATH,2097152)!=LAYOUT: raise RuntimeError('Unknown super layout. No partition resize or super writes permitted.')
    return value
def path_for(a,part,bootid,check=True):
    if part in LOGICAL:
        path='/dev/block/mapper/'+part
        cap,_=LOGICAL[part]
    else:
        path='/dev/block/by-name/'+part
        cap=PHYSICAL.get(part)
    pre=need('cat /proc/sys/kernel/random/boot_id',bootid)
    pre+=f'test -b {path}; b=$(readlink -f {path}); s=/sys/class/block/$(basename "$b"); test -d "$s"; '
    if part in LOGICAL:
        pre+=need('cat "$s/dm/name"',part)
        pre+='test "$(ls "$s/slaves")" = "$(basename "$(readlink -f /dev/block/by-name/super)")"; '
    else:
        pre+=f'grep -qx PARTNAME={part} "$s/uevent"; '
        if part in ('metadata','userdata'):
            pre+=need('readlink -f '+path,'/dev/block/'+('sda11' if part=='metadata' else 'sda15'))
    if cap is not None: pre+=need(f'blockdev --getsize64 {path}',cap)
    if check and part not in ('recovery_a','vbmeta_a'):
        pre+='test "$(ls -A "$s/holders")" = ""; '
        pre+=need(f'blockdev --getro {path}',0)
        pre+='mm=$(cat "$s/dev"); awk -v mm="$mm" \'$3==mm || $5=="/data" || $5=="/metadata" { bad=1 } END {exit bad}\' /proc/self/mountinfo; '
    pre+=f'blockdev --getsize64 {path}'
    return path,int(a.a('shell',script(pre)))
def backup(a,part,path,n,root):
    f=root/(part+'.before.bin')
    with f.open('xb') as out:
        a.a('exec-out',script(f'dd if={path} bs=1048576 count={n} iflag=count_bytes status=none'),stdout=out,limit=1000)
    h=digest(f)
    if f.stat().st_size!=n or hash_remote(a,path,n)!=h: raise RuntimeError('Backup readback mismatch: '+part)
    return {'file':f.name,'bytes':n,'sha256':h}
def offer(prompt, token):
    if input(prompt).strip()!=token: raise RuntimeError('Not confirmed')
def write(a,part,item,bootid):
    img,n,want=item
    path,cap=path_for(a,part,bootid)
    if n>cap or n%4096: raise RuntimeError('write range safety')
    with img.open('rb') as file:
        a.a('exec-in',script(f'dd of={path} bs=1048576 count={n} iflag=count_bytes conv=notrunc,fsync status=none'),stdin=file,limit=1600)
    if hash_remote(a,path,n)!=want: raise RuntimeError('Readback failed: '+part)
    if part in LOGICAL:
        a.a('shell',script('blockdev --flushbufs '+SUPER_PATH))
        if hash_remote(a,SUPER_PATH,n,LOGICAL[part][1])!=want: raise RuntimeError('Independent physical range readback failed: '+part)
    if hash_remote(a,SUPER_PATH,2097152)!=LAYOUT: raise RuntimeError('Super metadata changed unexpectedly')
    print('Verified write '+part,flush=True)
def wait_for(fn,timeout=75):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        try: return fn()
        except (RuntimeError,subprocess.TimeoutExpired,ValueError) as e: last=e
        time.sleep(2)
    raise RuntimeError(f'Device did not pass reconnect checks: {last}')
def install(args,payload):
    a=Runner(args.serial); a.bootloader()
    if args.preflight_only:
        print('Archive and Fastboot checks passed; no write or reboot. The recovery/layout check runs before installing.')
        return
    offer('Confirm already-verified R108 ABL and same-device independent TWRP; type R108-READY: ','R108-READY')
    a.f('reboot','recovery')
    bootid=wait_for(lambda:recovery(a))
    for part in tuple(LOGICAL)+tuple(PHYSICAL)+('vbmeta_a',):
        path_for(a,part,bootid)
    root=Path(args.backup_dir).resolve()
    root.mkdir(parents=True,exist_ok=False)
    state={'serial':a.serial,'recovery_boot_id':bootid,'layout':LAYOUT,'original':{}}
    for part in tuple(LOGICAL)+('boot_a','dtbo_a','recovery_a','vbmeta_a','metadata'):
        path,cap=path_for(a,part,bootid)
        n=payload[FILES[part]][1] if part in LOGICAL else cap
        if part=='vbmeta_a' and not 4096<=cap<=1048576: raise RuntimeError('Unexpected vbmeta size')
        state['original'][part]=backup(a,part,path,n,root)
        (root/'rollback.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
    for part in LOGICAL:
        h=state['original'][part]
        if hash_remote(a,SUPER_PATH,h['bytes'],LOGICAL[part][1])!=h['sha256']: raise RuntimeError('Mapper and physical range disagree: '+part)
    state['original']['userdata-header']=backup(a,'userdata-header',path_for(a,'userdata',bootid)[0],8192,root)
    (root/'rollback.json').write_text(json.dumps(state,indent=2),encoding='utf-8')
    prev=(root/state['original']['vbmeta_a']['file']).read_bytes()
    if len(prev)<124 or prev[:4]!=b'AVB0': raise RuntimeError('Unknown prior vbmeta format; no writes')
    requires_test_avb=int.from_bytes(prev[120:124],'big')&3!=3
    if requires_test_avb:
        offer('Test AVB disables verification on this unlocked test device. Type TEST-AVB to allow the vbmeta_a change: ','TEST-AVB')
    print('The original userdata itself is NOT backed up. A format will make its original contents inaccessible. Test device only.')
    offer(f'Type ERASE-{a.serial} to replace system/vendor and initialize this tablet: ',f'ERASE-{a.serial}')
    recovery(a,bootid)
    for p in ('system_a','vendor_a','metadata'):
        write(a,p,payload[FILES[p]],bootid)
    u,_=path_for(a,'userdata',bootid)
    if hash_remote(a,u,8192)!=state['original']['userdata-header']['sha256']: raise RuntimeError('Userdata changed after backup; stopped before clearing marker')
    a.a('shell',script(f'dd if=/dev/zero of={u} bs=4096 count=2 conv=notrunc,fsync status=none'))
    if hash_remote(a,u,8192)!=hashlib.sha256(bytes(8192)).hexdigest(): raise RuntimeError('Blank-data marker did not verify')
    a.a('reboot','bootloader')
    wait_for(a.bootloader)
    if requires_test_avb and int(a.var('partition-size:vbmeta_a'),0)!=len(prev): raise RuntimeError('Unexpected vbmeta partition; review rollback')
    for p in ('dtbo_a','boot_a'):
        a.f('flash',p,str(payload[FILES[p]][0]))
    # Optional developer-only vbmeta image, preserving this device's prior index fields.
    if requires_test_avb:
        avb=bytearray(payload['vbmeta-test-a.img'][0].read_bytes())
        if avb[:4]!=b'AVB0' or int.from_bytes(avb[120:124],'big')!=3:
            raise RuntimeError('Unexpected developer AVB header')
        avb[112:120]=prev[112:120]
        avb[124:128]=prev[124:128]
        local=root/'vbmeta-test-device.img'
        with local.open('xb') as f: f.write(avb)
        a.f('flash','vbmeta_a',str(local))
    a.f('reboot')
    print('First boot started, NOT yet verified. Confirm encrypted /data and authorized ADB; then use normal boot image. See README.')
def finish(args,payload):
    a=Runner(args.serial)
    aid=args.android_serial or args.serial
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]{2,63}',aid):
        raise RuntimeError('Invalid Android ADB serial')
    def ap(prop):
        return a.cmd([a.adb,'-s',aid,'shell','getprop',prop])[0]
    if ap('ro.boot.serialno')!=args.serial or ap('ro.boot.slot_suffix')!='_a':
        raise RuntimeError('Android identity or slot does not match')
    if ap('sys.boot_completed')!='1' or (ap('ro.crypto.state'),ap('ro.crypto.type'))!=('encrypted','file'):
        raise RuntimeError('Android boot or file encryption has not passed')
    mounts=a.cmd([a.adb,'-s',aid,'shell','cat','/proc/mounts'])[0].splitlines()
    if not any(re.search(r'^/dev/block/dm-\d+ /data f2fs ',x) for x in mounts):
        raise RuntimeError('Encrypted physical F2FS mount not found')
    offer(f'Type NORMAL-{args.serial} to replace initial boot with no-format boot: ',f'NORMAL-{args.serial}')
    a.cmd([a.adb,'-s',aid,'reboot','bootloader'])
    wait_for(a.bootloader)
    a.f('flash','boot_a',str(payload['boot-normal-a.img'][0]))
    a.f('reboot')
    print('Normal boot selected. Verify boot completes, ADB is authorized, and test data persists.')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--serial');p.add_argument('--android-serial');p.add_argument('--backup-dir');mode=p.add_mutually_exclusive_group();mode.add_argument('--preflight-only',action='store_true');mode.add_argument('--verify-package',action='store_true');mode.add_argument('--finish',action='store_true')
    args=p.parse_args(); payload=load_payloads()
    if args.verify_package: print('All package images verified locally'); return
    if not args.serial: args.serial=input('Exact Fastboot serial: ').strip()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:-]{2,63}',args.serial): p.error('Invalid serial')
    if not args.preflight_only and not args.backup_dir:
        args.backup_dir=str(BASE.parent/('TB371FC-backup-'+args.serial+'-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')))
    if args.finish: finish(args,payload)
    else: install(args,payload)
if __name__=='__main__':
    try: main()
    except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,KeyboardInterrupt) as err:
        print(f'STOP: {err}. No retries of writes. If any partition was touched, do not boot until recovery or rollback is reviewed.',file=sys.stderr)
        sys.exit(1)

