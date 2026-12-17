#!/usr/bin/env bash
set -euo pipefail
b=/mnt/d/capture/test-281-native-fast-persistent
a=$b/dot-adsp-r2-early-pas
old=/var/tmp/tb371fc-251-splash.cqJyne
out=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
src=$(readlink -f "$out/source")
w=$(mktemp -d /var/tmp/tb371fc-r2-adsp-builtin.XXXXXX)
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=ack-native
echo "WORK=$w"
trap 'rc=$?; echo "EXIT=$rc"; printf "%s\n" "$rc" > "$a/builtin-fw-build.exit"' EXIT
printf '%s  %s\n' bcae3867256e4e648f29e1994c88e1ce32d0b2fa9d0f9cb2809bf9aafe65352a "$old/Image" | sha256sum --check
mkdir -p "$w/fw"
python3 -B - "$b" "$out" "$w" <<'PY'
import hashlib, pathlib, re, shutil, sys
b,out,w=map(pathlib.Path,sys.argv[1:])
conf=(out/'.config').read_text()
orig=re.search(r'^CONFIG_EXTRA_FIRMWARE="(.*)"$',conf,re.M).group(1).split()
origdir=pathlib.Path(re.search(r'^CONFIG_EXTRA_FIRMWARE_DIR="(.*)"$',conf,re.M).group(1))
assert len(orig)==7
p=b/'dot-adsp-probe-6'
adsp={}
for line in (p/'firmware.sha256').read_text().splitlines():
 h,n=line.split()
 assert re.fullmatch(r'adsp\.(mdt|b\d\d)',n)
 q=p/'payload'/n
 assert hashlib.sha256(q.read_bytes()).hexdigest()==h
 adsp[n]=q
assert len(adsp)==20
for n,f in ([(n,origdir/n) for n in orig]+list(adsp.items())):
 target=w/'fw'/n; target.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(f,target)
 assert f.read_bytes()==target.read_bytes()
(w/'original.names').write_text('\n'.join(orig)+'\n')
(w/'adsp.names').write_text('\n'.join(adsp)+'\n')
PY
for t in source objects; do mkdir -p "$w/$t"/{lower,upper,work}; done
unshare --mount --propagation private bash -s -- "$src" "$out" "$w" "$old" <<'NS'
set -euo pipefail
src=$1; out=$2; w=$3; old=$4
for t in source objects; do
 if [[ $t == source ]]; then target=$src; else target=$out; fi
 mount --bind "$target" "$w/$t/lower"
 mount -o remount,bind,ro "$w/$t/lower"
 mount -t overlay overlay -o "lowerdir=$old/$t/upper:$w/$t/lower,upperdir=$w/$t/upper,workdir=$w/$t/work" "$target"
done
cmp "$old/Image" "$out/arch/arm64/boot/Image"
cp "$out/.config" "$w/config.baseline"
cp "$out/vmlinux.symvers" "$w/symvers.baseline"
cp "$out/include/config/kernel.release" "$w/release.baseline"
names=$(cat "$w/original.names" "$w/adsp.names" | paste -sd' ')
"$src/scripts/config" --file "$out/.config" --set-str EXTRA_FIRMWARE "$names" --set-str EXTRA_FIRMWARE_DIR "$w/fw"
make -C "$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j8 Image
cmp "$w/release.baseline" "$out/include/config/kernel.release"
diff -u <(sort "$w/symvers.baseline") <(sort "$out/vmlinux.symvers")
cmp <(grep -v '^CONFIG_EXTRA_FIRMWARE' "$w/config.baseline") <(grep -v '^CONFIG_EXTRA_FIRMWARE' "$out/.config")
cp "$out/arch/arm64/boot/Image" "$w/Image"
cp "$out/.config" "$w/config.builtin"
cp "$out/vmlinux.symvers" "$w/symvers.builtin"
NS
gzip -n -6 -c "$w/Image" > "$w/Image.gz"
python3 -B - "$b" "$a" "$w" <<'PY'
from pathlib import Path
import gzip, hashlib, json, re, runpy, struct, sys
b,a,w=map(Path,sys.argv[1:])
sha=lambda x:hashlib.sha256(x).hexdigest()
p=runpy.run_path(str(b/'dot-github-handoff/usb-r1/pack_usb_r1.py'))
base=(a/'boot-r2-adsp-early-pas-OFFLINE.img').read_bytes()
assert sha(base)=='45cdab603fbf3fbe3cb1633b70751abd7db552216516703a0c65e2bd08466b74'
h,k,r,d=p['split'](base)
assert sha(k)=='88c4e050690c3d4c7fcc6535e584b09831858adcce7455280216d73a8ae6c6bb'
z=(w/'Image.gz').read_bytes()
raw=(w/'Image').read_bytes()
assert gzip.decompress(z)==raw and raw[56:60]==b'ARM\x64'
oldraw=gzip.decompress(k)
fw={}
for n in (w/'original.names').read_text().splitlines()+(w/'adsp.names').read_text().splitlines():
 f=(w/'fw'/n).read_bytes()
 assert raw.find(f)>=0 and (n.encode()+b'\0') in raw
 fw[n]={'bytes':len(f),'sha256':sha(f)}
 hh=sha(f)
 assert re.fullmatch('[a-f0-9]{64}',hh)
header=bytearray(h)
struct.pack_into('<I',header,8,len(z))
header[576:608]=p['digest'](z,r,d)
packed=bytes(header)+b''.join(part.ljust(p['align'](len(part)),b'\0') for part in (z,r,d))
assert len(packed)<=len(base)
packed=packed.ljust(len(base),b'\0')
assert p['split'](packed)==(bytes(header),z,r,d)
assert bytes(header)[0:8]==h[0:8] and bytes(header)[12:576]==h[12:576] and bytes(header)[608:]==h[608:]
dst=a/'boot-r2-adsp-kernelfw-OFFLINE.img'
with dst.open('xb') as fd: fd.write(packed)
assert dst.read_bytes()==packed
j={'boot_sha256':sha(packed),'embedded_ramdisk_sha256':sha(r),'embedded_dtb_sha256':sha(d),
   'kernel_sha256':sha(raw),'kernel_gzip_sha256':sha(z),
   'old_image_header_span':struct.unpack_from('<Q',oldraw,16)[0],
   'new_image_header_span':struct.unpack_from('<Q',raw,16)[0],
   'ramdisk_and_dtb_unchanged':True,'abi_unchanged':True,'firmware':fw,'not_booted':True}
(a/'builtin-fw-result.json').write_text(json.dumps(j,indent=2)+'\n')
print(json.dumps({k:v for k,v in j.items() if k!='firmware'},indent=2))
PY
