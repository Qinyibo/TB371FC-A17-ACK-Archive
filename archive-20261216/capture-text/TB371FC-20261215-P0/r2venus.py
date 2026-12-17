from p0device import *
name=sys.argv[1]
data=Path('r2dex/classes.dex').read_bytes()
check(sh('getprop vendor.minigbm.debug')=='' and 'Asleep' in sh('dumpsys power'),'start')
check(sh('cat /sys/class/video4linux/video0/name')=='qcom-venus-decoder','device')
check('360287970189639681' in str(display()),'modifier')
cmd="""set -eo pipefail
p=$(mktemp /data/local/tmp/r2surf.XXXXXXXX)
trap 'rm "$p"' EXIT
base64 -d > "$p"
chmod 400 "$p"
test "$(sha256sum "$p" | cut -d' ' -f1)" = """+hashlib.sha256(data).hexdigest()+"""
CLASSPATH="$p" app_process64 /system/bin R2Surface"""
start=sh('cat /proc/uptime')
with sp.Popen(adb+['shell','-T',cmd],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE) as p:
 p.stdin.write(base64.b64encode(data));p.stdin.close()
 head=bytearray()
 while True:
  l=p.stdout.readline()
  if not l:raise ValueError((head,p.stderr.read()))
  head.extend(l)
  if l.startswith(b'acquired=1 '):break
 fd=root('cat /sys/class/video4linux/video0/name; ls -l /proc/$(pidof android.hardware.media.c2-default-service)/fd | grep /dev/video0')
 log(name+'.live',[fd,snap(),display(),sh('getprop vendor.minigbm.debug')])
 tail=p.stdout.read()
 proc=sp.CompletedProcess(p.args,p.wait(timeout=35),bytes(head)+tail,p.stderr.read())
stop=sh('cat /proc/uptime')
raw=proc.stdout.decode()+proc.stderr.decode()
Path(name+'.log').write_text(start+'\n'+raw+'\n'+stop,encoding='utf8')
print(raw[:1400],raw[-390:])
logcat=sh('logcat -d -v monotonic -s CCodec MediaCodec Codec2Client V4L2Decoder V4L2DecodeComponent Gralloc5 minigbm BufferQueueProducer SurfaceTexture')
lines=[x for x in logcat.splitlines() if re.match(r'^\s*\d+\.',x) and float(x.split()[0])>=float(start.split()[0])]
Path(name+'.codec').write_text('\n'.join(lines),encoding='utf8')
k=root('dmesg')
Path(name+'.dmesg').write_text('\n'.join(x for x in k.splitlines() if re.match(r'^\[\s*\d+\.',x) and float(x[1:].split(']')[0])>=float(start.split()[0]) and re.search('drm|gpu|v4l2|venus|dma.buf|c2|mesa',x,re.I)),encoding='utf8')
check(not sh('find /data/local/tmp -maxdepth 1 -name "r2surf.*"'),'cleanup')
proc.check_returncode()
check('EOS=true sent=2700 acquired=2700 timestampsMatched=2700' in raw,'frames')
