from p01device import sh,root,check,adb,sp,Path,time
def ident():
 check(sh("getprop ro.serialno; getprop ro.product.device; getprop ro.product.board; getprop ro.boot.slot_suffix").splitlines()==['TB371FC-UNIT-A','tb371fc','spinel','_a'],'identity')
 return sh("cat /proc/sys/kernel/random/boot_id")
def test(name):
 s=sh('cat /proc/uptime; settings get system min_refresh_rate; settings get system peak_refresh_rate; cmd display get-active-mode 0; dumpsys SurfaceFlinger --planner; dumpsys SurfaceFlinger | grep -E "renderRate=|activeMode=|duration:.*SF duration"; dumpsys power | grep mWakefulness')
 Path(name+'.txt').write_text(s,encoding='utf8')
 print(s,flush=True)
 check(s.splitlines()[1:3]==['144.0','144.0'] and 'renderRate=144.00 Hz' in s and 'vsyncRate=144.00 Hz' in s and s.count('8500000 ns')==3 and 'Planner is disabled' in s,'display settings')
before=Path('close-preboot.txt').read_text(encoding='utf8').splitlines()[1]
sp.run(adb+['wait-for-device'],check=True,timeout=70)
end=time.monotonic()+60
while time.monotonic()<end:
 if sh('getprop sys.boot_completed')=='1':break
else:raise TimeoutError('sys.boot_completed')
after=ident()
print(before,after,flush=True)
check(before!=after,'boot id')
sh('input keyevent WAKEUP')
test('close-boot')
image=root('head -c 109228032 /dev/block/mapper/vendor_a | sha256sum')
print(image,flush=True)
check(image.split()[0]=='396036e253e6ff49c908ce5d0afb096fcb8a2951f694cd079ba9fbf438ad549e','vendor readback')

