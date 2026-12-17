from pathlib import Path
import subprocess as S,tempfile,os,hashlib,time
r=Path('/mnt/d/capture/test-281-native-fast-persistent/dot-adsp-r2-early-pas/audio-reference')
f=r/'0003-wip-ASoC-codecs-add-support-for-TFA98xx-based-on-dow.patch'
for i in range(40):
 if f.is_file() and f.stat().st_size>50000:break
 time.sleep(1)
assert f.is_file() and f.stat().st_size>50000
base=Path('/var/tmp/tb371fc-222-fbe-quota.kgMWlt'); src=(base/'source').resolve()
work=Path(tempfile.mkdtemp(prefix='tb371fc-ack618-tfa-',dir='/var/tmp'))
print('WORK',work,'upstream_patch_sha256',hashlib.sha256(f.read_bytes()).hexdigest(),flush=True)
S.run(['git','apply','--include=sound/soc/codecs/tfa98xx-downstream/*',str(f)],cwd=work,check=True)
m=work/'sound/soc/codecs/tfa98xx-downstream'
assert all((m/(x+'.c')).exists() for x in ('tfa98xx','tfa_container','tfa_dsp','tfa_init'))
g=m/'tfa_dsp.c'; source=g.read_text()
def guard(a,b):
 global source
 assert source.count(a)==1,a
 i=source.index('{',source.index(a))+1
 source=source[:i]+'\n\t'+b+'\n'+source[i:]
guard('void tfa98xx_key2(struct tfa_device *tfa, int lock)\n{','if (!lock)\n\t\treturn; /* TB371FC probe-only: never unlock amplifier MTP */')
guard('enum Tfa98xx_Error tfa98xx_set_mtp(struct tfa_device *tfa, uint16_t value,','return Tfa98xx_Error_Bad_Parameter; /* TB371FC: nonvolatile write blocked */')
guard('enum tfa_error tfa_dev_mtp_set(struct tfa_device *tfa, enum tfa_mtp item,','return tfa_error_bad_param; /* TB371FC: nonvolatile write blocked */')
g.write_text(source)
headers=''.join((src/x).read_text() for x in ['include/sound/soc.h','include/sound/soc-component.h'])
if 'snd_soc_component_to_dapm(' not in headers and 'snd_soc_component_get_dapm(' in headers:
 for p in m.glob('*.c'):
  old=p.read_text()
  new=old.replace('snd_soc_component_to_dapm(', 'snd_soc_component_get_dapm(')
  if new!=old:p.write_text(new)
(m/'Kbuild').write_text('obj-m += snd-soc-tfa98xx.o\nsnd-soc-tfa98xx-objs := tfa98xx.o tfa_container.o tfa_dsp.o tfa_init.o\nccflags-y += -Wno-error\n')
ns='''
set -eu
b=$1; w=$2; m=$3; s=$4
for tree in inputs objects; do
 mkdir -p "$w/$tree"/{lower,upper,work}
 if [ "$tree" = inputs ]; then v=$s; else v=$b; fi
 mount --bind "$v" "$w/$tree/lower"
 mount -o remount,bind,ro "$w/$tree/lower"
 mount -t overlay overlay -o "lowerdir=$w/$tree/lower,upperdir=$w/$tree/upper,workdir=$w/$tree/work" "$v"
done
make -C "$b" ARCH=arm64 LLVM=1 LLVM_IAS=1 M="$m" -j4 modules
'''
env=dict(os.environ,PATH='/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:'+os.environ['PATH'])
with (r/'tfa-ack618-offline-build.log').open('w') as out:
 q=S.run(['unshare','--mount','--propagation','private','bash','-c',ns,'--',str(base),str(work),str(m),str(src)],stdout=out,stderr=S.STDOUT,env=env)
print('BUILD_EXIT',q.returncode,flush=True)
if q.returncode==0:
 k=m/'snd-soc-tfa98xx.ko'; print('MODULE',k,hashlib.sha256(k.read_bytes()).hexdigest(),flush=True)
 for arg in ('vermagic','depends','alias'):
  S.run(['modinfo','-F',arg,str(k)],check=True)
raise SystemExit(q.returncode)
