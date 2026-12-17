from gate2 import run,root,adb,sn,battery
import subprocess as sp,sys
s,v,_=battery('device')
assert s>=25 and v>=3650000
d=root/'music02'/sys.argv[1]
d.mkdir()
assert run('shell','cat /proc/asound/card0/pcm0p/sub0/status')=='closed'
assert run('shell','sha256sum /dev/tb371fc-m1b-aaudio').split()[0]=='ce9ea5f111d49608aede248d5fae03f2231205419e1da6280cc2aa9e2c951499'
pid=int(run('shell','pidof android.hardware.audio.service-aidl.tb371fc'))
with (d/'hal.txt').open('xb') as log:
    p=sp.Popen([adb,'-s',sn,'shell',f'logcat --pid={pid} -v monotonic -T 1 -b all |head -n 500'],stdout=log)
    try:
        print(run('shell','cat /proc/uptime'))
        test=sp.Popen([adb,'-s',sn,'shell','timeout 10 su 2000 /dev/tb371fc-m1b-aaudio'],stdout=sp.PIPE,stderr=sp.STDOUT)
        try:
            buf=test.communicate(timeout=1.55)[0]
        except sp.TimeoutExpired:
            for name,cmd in [('pcm','cat /proc/asound/card0/pcm0p/sub0/{status,hw_params} /proc/asound/card0/pcm2c/sub0/{status,hw_params}'),('af','dumpsys media.audio_flinger |grep -E "Output thread|Input thread|Standby:|Frames written|Frames read|Sample rate:"')]:
                capture=run('shell',cmd)
                print(capture[:630])
                (d/(name+'.txt')).write_text(capture)
            buf=test.communicate(timeout=11)[0]
        print(test.returncode,buf)
        (d/'result.txt').write_bytes(buf)
        (d/'kernel.txt').write_text(run('shell','dmesg |grep -Ei "pcm|q6asm|q6afe|asoc|wcd938|audio|TX_MACRO|DPCM|soundwire" |tail -60'),encoding='utf8')
    finally:
        if p.poll() is None:p.terminate()
        p.wait(timeout=3)
print((d/'hal.txt').stat().st_size)
sys.exit(test.returncode)

