"""TB371FC, captures timing and routing only. Does not start or stop media."""
import pathlib,re,subprocess,sys,time
from threading import Event
adb=[sys.argv[1],"-s","TB371FC-UNIT-A","shell"]
out=pathlib.Path(sys.argv[2])
out.mkdir()
def shell(s):
    return subprocess.check_output(adb+[s],timeout=10,text=True,encoding='utf-8').strip()
def save(name,data):
    (out/name).write_text(data+'\n',encoding='utf-8')
uid=re.fullmatch(r"package:com\.luna\.music uid:(\d+)",shell("pm list packages -U com.luna.music"))[1]
print('Luna UID',uid)
begin=time.monotonic()
for i in range(int(sys.argv[3])):
    Event().wait(max(0,begin+i*1.25-time.monotonic()))
    s=shell('cat /proc/uptime /proc/asound/card0/pcm0p/sub0/{status,hw_params} /proc/asound/card0/pcm2c/sub0/status;dumpsys media.audio_flinger')
    lines=s.splitlines()
    fields=lines[:next((i for i,t in enumerate(lines) if t.strip()=='closed' and i>0),2)+1]
    if any('RUNNING' in t or 'XRUN' in t for t in lines[:22]):fields=lines[:24]
    fields+=[t[:220] for t in lines if any(q in t for q in ('Output thread','Standby:', 'Frames written:', 'Hal stream','Hal format:','Underrun','underrun','Sample rate:',uid+' '))]
    save('pcm-%02d.txt'%i,'\n'.join(fields))
    print(i,lines[0].split()[0],' '.join(t.strip() for t in fields if re.search('^(state:|hw_ptr|appl_ptr|closed)|Frames written:|Standby:',t))[:189],flush=True)
s=shell('dmesg')
save('amps.txt','\n'.join(t for t in s.splitlines() if re.search('TB371FC_GROUP:|tfa98xx .*mute_stream|[Xx][Rr][Uu][Nn]|wcd938|q6asm|TDM_RX|snd_pcm',t))[-10000:])
s=shell('logcat -b all -d -t 7500 -s AHAL_StreamAlsaBase AHAL_StreamAlsaNonBlock AHAL_StreamPrimary AudioFlinger AudioTrack')
save('hal.txt','\n'.join(t for t in s.splitlines() if re.search('timestamp|position|[Uu]nderrun|[Xx][Rr][Uu][Nn]|ALSA|write failed',t))[-4000:])

