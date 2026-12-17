from gate2 import run,root,adb,sn,battery
import subprocess as sp
import sys,time
s,v,_=battery('device')
assert s>=25 and v>=3650000
out=root/'music02'/sys.argv[1]
out.mkdir()
def save(fn,cmd):
    s=run("shell",cmd,timeout=12)
    (out/fn).write_text(s+"\n",encoding="utf8")
    return s
assert save('before.txt','cat /proc/asound/card0/pcm0p/sub0/status')=='closed'
proc=sp.Popen([adb,'-s',sn,'shell','su','2000','/dev/tb371fc-m1b-aaudio'],stdout=sp.PIPE,stderr=sp.STDOUT)
try:
    res=proc.communicate(timeout=1.55)
except sp.TimeoutExpired:
    print(save('active.txt','cat /proc/uptime /proc/asound/card0/pcm0p/sub0/{status,hw_params} /proc/asound/card0/pcm2c/sub0/{status,hw_params}'))
    save('mix.txt','dumpsys media.audio_flinger |grep -E "Output thread|Input thread|Standby:|Frames written|Frames read|Sample rate:|2000 "')
    res=proc.communicate(timeout=10)
text=res[0].decode(errors='replace')
print(text)
(out/'result.txt').write_text(text,encoding="utf8")
save("amps.txt",'dmesg |grep -E "TB371FC_GROUP:|wcd938|XRUN|TX_MACRO|MultiMedia2" |tail -32')
raise SystemExit(proc.returncode)

