import subprocess as sp,time
from gate2 import root,run,adb,sn,battery
d=root/'music02/tone02'
s,v,_=battery('device')
assert s>=25 and v>=3650000
d.mkdir()
def log(name,cmd):
    val=run('shell',cmd,timeout=13)
    (d/name).write_text(val+'\n',encoding='utf8')
    print(name,len(val),val[:130])
begin=run('shell','cat /proc/uptime').split()[0]
assert run('shell','cat /proc/asound/card0/pcm0p/sub0/status')=='closed'
p=sp.Popen([adb,'-s',sn,'shell','timeout 16 su 2000 /dev/tb371fc-m1b-aaudio'],stdout=sp.PIPE,stderr=sp.STDOUT)
for i,sec in enumerate([.7,1.4,2.4,4]):
    try:
        v=p.communicate(timeout=sec)[0]
        break
    except sp.TimeoutExpired:
        log('snap%s.txt'%i,'''cat /proc/uptime /proc/asound/card0/pcm2c/sub0/{status,hw_params} /proc/asound/card0/pcm0p/sub0/status
tinymix -D 0 |grep -Ei "MultiMedia2 Mixer TX_CODEC_DMA_TX_3|TX_AIF1_CAP Mixer DEC0|TX_DEC0 Volume|TX DMIC MUX0|TX DEC0 MUX|TX0 MODE|TX SMIC MUX0|ADC1 Switch|ADC1_MIXER Switch|ADC1 Volume"
dumpsys media.audio_flinger |grep -E "Input thread|Frames read|Frames written|Standby:|Audio source"
ps -AT|grep -E "AudioIn_|reader|aaudio|writer|StreamIn"''')
        log('app%s.txt'%i,'''logcat -d -t 10000 -v monotonic -s AHAL_StreamAlsaBase AHAL_StreamAlsaNonBlock AHAL_Module AHAL_StreamPrimary TB371FCPrimaryRoute audio_route AudioFlinger AudioRecord AAudio audio_hw_primary AudioPolicyManager alsa_device_proxy |grep -v "presentation position" |tail -100''')
        log('kernel%s.txt'%i,'''dmesg |grep -iE 'asoc|snd|pcm|wcd|txmacro|soundwire|q6asm|q6apm|tfa98|audio|xrun|DSP|q6afe|routing|DPCM' |tail -65''')
else:
    v=p.communicate(timeout=20)[0]
print(v.decode(errors="replace"),p.returncode)
(d/'result.txt').write_bytes(v)
raise SystemExit(p.returncode)

