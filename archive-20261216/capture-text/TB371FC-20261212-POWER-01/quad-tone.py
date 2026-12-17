from gate2 import run,root,adb,sn,battery
import array,wave,math,subprocess,hashlib,sys
rate=48000
f=root/"music02/locate.wav"
if sys.argv[1]=='make':
    data=array.array("h",[0])*(rate*13*4)
    for slot in range(4):
        for n in range(slot+1):
            begin=rate*(1+3*slot)+n*24000
            for i in range(14400):
                data[(begin+i)*4+slot]=round(640*min(1,i/720,(14399-i)/720)*math.sin(2*math.pi*880*i/rate))
    with wave.open(str(f),"wb") as w:
        w.setparams((4,2,rate,0,"NONE",""))
        w.writeframes(data)
    run("shell","test ! -e /dev/m1-quad.wav")
    print(run("push",str(f),"/dev/m1-quad.wav"))
h=hashlib.sha256(f.read_bytes()).hexdigest()
assert run('shell','sha256sum /dev/m1-quad.wav').split()[0]==h
if sys.argv[1]=='play':
    s,v,_=battery("device")
    assert s>=25 and v>=3650000
    print(run("shell", """set -eu
test "$(cat /proc/asound/card0/pcm0p/sub0/status)" = closed
test "$(tinymix -D 0 174)" = "PRIMARY_TDM_RX_0 Audio Mixer MultiMedia1: Off"
trap 'tinymix -D 0 174 0' EXIT
tinymix -D 0 174 1
tinyplay /dev/m1-quad.wav -D 0 -d 0 -p 1440 -n 4""",timeout=22))

