set -euo pipefail
b=/mnt/d/capture/test-281-native-fast-persistent
a="$b/dot-adsp-r2-early-pas"
o="$a/live-kernelfw-1"
base=/var/tmp/tb371fc-r2-adsp-builtin.P828ZN
obj=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
src=$(readlink -f "$obj/source")
w=$(mktemp -d /var/tmp/tb371fc-native-q6.XXXXXX)
printf '%s\n' "$w" > "$o/native-q6-build-work.txt"
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=ack-native
for t in source objects; do mkdir -p "$w/$t"/{lower,upper,work}; done
unshare --mount --propagation private bash -s -- "$w" "$src" "$obj" "$base" "$a" <<'INNER'
set -euo pipefail
w=$1;src=$2;obj=$3;base=$4;a=$5
for t in source objects; do
 if [ "$t" = source ]; then target=$src; else target=$obj; fi
 mount --bind "$target" "$w/$t/lower"
 mount -o remount,bind,ro "$w/$t/lower"
 mount -t overlay overlay -o "lowerdir=$base/$t/upper:$w/$t/lower,upperdir=$w/$t/upper,workdir=$w/$t/work" "$target"
done
cmp "$base/Image" "$obj/arch/arm64/boot/Image"
cfg="$src/scripts/config"
declare -a opts
opts=(SOUND SND SND_TIMER SND_PCM SND_DMAENGINE_PCM SND_COMPRESS_OFFLOAD SND_SOC
 SND_SOC_QCOM SND_SOC_QCOM_COMMON SND_SOC_SPDIF
 QRTR QRTR_SMD QCOM_PD_MAPPER QCOM_PDR_HELPERS QCOM_PDR_MSG QCOM_QMI_HELPERS
 QCOM_APR SND_SOC_QDSP6_COMMON SND_SOC_QDSP6_CORE SND_SOC_QDSP6_AFE
 SND_SOC_QDSP6_AFE_DAI SND_SOC_QDSP6_AFE_CLOCKS SND_SOC_QDSP6_ADM
 SND_SOC_QDSP6_ROUTING SND_SOC_QDSP6_ASM SND_SOC_QDSP6_ASM_DAI SND_SOC_QDSP6)
for k in "${opts[@]}"; do
 if ! grep -qE "^CONFIG_${k}=[my]$" "$obj/.config"; then
    if [ "$k" = SND_SOC_SPDIF ] && grep -q '^CONFIG_SND_SOC_SPDIF_TX=[my]$' "$obj/.config"; then
      "$cfg" --file "$obj/.config" --enable SND_SOC_SPDIF_TX
      continue
    fi
    echo "unexpected config symbol: $k" >&2; exit 2
 fi
 "$cfg" --file "$obj/.config" --enable "$k"
done
cp "$a/audio-reference/tb371fc-tdm-diag.c" "$src/sound/soc/qcom/tb371fc-tdm-diag.c"
cat >> "$src/sound/soc/qcom/Kconfig" <<'KCFG'

config SND_SOC_TB371FC_COLD_DIAG
	bool "TB371FC cold-start dummy codec diagnostic"
	depends on SND_SOC_QCOM=y && SND_SOC_QDSP6=y
	select SND_SOC_QCOM_COMMON
KCFG
printf '\nobj-$(CONFIG_SND_SOC_TB371FC_COLD_DIAG) += tb371fc-tdm-diag.o\n' >> "$src/sound/soc/qcom/Makefile"
"$cfg" --file "$obj/.config" --enable SND_SOC_TB371FC_COLD_DIAG
make -C "$obj" ARCH=arm64 LLVM=1 LLVM_IAS=1 olddefconfig
for k in "${opts[@]}"; do
 if [ "$k" = SND_SOC_SPDIF ] && grep -q '^CONFIG_SND_SOC_SPDIF_TX=y$' "$obj/.config"; then continue; fi
 grep -qx "CONFIG_$k=y" "$obj/.config" || { echo "Kconfig did not retain $k"; exit 3; }
done
cp "$obj/.config" "$w/config.native-q6"
make -C "$obj" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j8 Image
cmp "$base/release.baseline" "$obj/include/config/kernel.release"
cp "$obj/vmlinux.symvers" "$w/symvers.native-q6"
cp "$obj/arch/arm64/boot/Image" "$w/Image"
INNER
gzip -n -6 -c "$w/Image" > "$w/Image.gz"
python3 -B - "$b" "$a" "$o" "$w" "$base" <<'PY2'
import json,hashlib,os,runpy,struct,subprocess,sys
from pathlib import Path
b,a,o,w,v=map(Path,sys.argv[1:])
def sy(f):
 return {x.split()[1]: x.split()[0] for x in f.read_text().splitlines() if len(x.split())>2}
q1,q2=sy(v/'symvers.builtin'),sy(w/'symvers.native-q6')
missing=[k for k,x in q1.items() if q2.get(k)!=x]
assert not missing,missing[:48]
sha=lambda x:hashlib.sha256(x).hexdigest()
base=o/'boot-r2-audio64-CANDIDATE-NOT-FLASHED.img'
raw=base.read_bytes()
assert sha(raw)=='2243fd83f4dd45ce608585afc46ae204df9d5d1f87b687cc7d6abc73925e67cf'
p=runpy.run_path(str(b/'dot-github-handoff/usb-r1/pack_usb_r1.py'))
h,_,r,d=p['split'](raw)
f=w/'base.dtb';f.write_bytes(d)
def cmd(*x):
 return subprocess.check_output([str(t) for t in x],text=True).strip()
for path in ('/tb371fc-diag-codec','/tb371fc-tdm-diag'):
 assert cmd('fdtget','-ts',f,path,'status')=='disabled'
 cmd('fdtput','-ts',f,path,'status','okay')
for addr in range(0x34,0x38):
 path=f'/soc@0/geniqup@8c0000/i2c@884000/tfa98xx@{addr:x}'
 assert cmd('fdtget','-ts',f,path,'status')=='disabled'
z=(w/'Image.gz').read_bytes()
nd=f.read_bytes()
hh=bytearray(h)
struct.pack_into('<I',hh,8,len(z));struct.pack_into('<I',hh,1648,len(nd))
hh[576:608]=p['digest'](z,r,nd)
out=bytes(hh)+b''.join(d.ljust(p['align'](len(d)),b'\0') for d in [z,r,nd])
assert len(out)<=len(raw);out=out.ljust(len(raw),b'\0')
assert p['split'](out)==(bytes(hh),z,r,nd)
part=o/'boot-r2-audio64-q6builtin-DIGITAL-NOT-FLASHED.img'
with part.open('xb') as g:g.write(out)
print(json.dumps(dict(image_sha256=sha(out),same_abi_exports=len(q1),speaker_codecs_disabled=True,ramdisk_unchanged=True,private_build=str(w))))
PY2
