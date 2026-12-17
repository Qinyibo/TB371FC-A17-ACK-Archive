#!/bin/bash
set -euo pipefail
old=/var/tmp/tb371fc-251-splash.cqJyne
out=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
src=$(readlink -f "$out/source")
dest=/mnt/d/capture/test-281-native-fast-persistent/dot-usb-r2-live
patch=$dest/../dot-github-handoff/checkout/tools/ack-workflow/ufs-native-281/usb-r2/tb371fc-adb-keepawake-candidate.patch
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=ack-native
work=$(mktemp -d /var/tmp/tb371fc-r3-repro.XXXXXX)
exec > >(tee -a "$dest/usb-r3-image-build.log") 2>&1
echo "WORK $work"
sha256sum "$old"/Image "$old"/objects/upper/arch/arm64/boot/Image "$patch"
cmp "$old"/Image "$old"/objects/upper/arch/arm64/boot/Image
test "$(sha256sum "$old"/Image | cut -d' ' -f1)" = bcae3867256e4e648f29e1994c88e1ce32d0b2fa9d0f9cb2809bf9aafe65352a
for tree in source objects; do mkdir -p "$work/$tree"/{lower,upper,work}; done
unshare --mount --propagation private bash -s -- "$src" "$out" "$work" "$old" "$patch" <<'NS'
set -euo pipefail
src=$1; out=$2; work=$3; old=$4; patch=$5
for tree in source objects; do
 if [[ $tree == source ]]; then target=$src; else target=$out; fi
 mount --bind "$target" "$work/$tree/lower"
 mount -o remount,bind,ro "$work/$tree/lower"
 mount -t overlay overlay -o "lowerdir=$old/$tree/upper:$work/$tree/lower,upperdir=$work/$tree/upper,workdir=$work/$tree/work" "$target"
done
cmp "$old/Image" "$out/arch/arm64/boot/Image"
cmp "$old/vmlinux.symvers" "$out/vmlinux.symvers" 2>/dev/null || cmp "$old/objects/upper/vmlinux.symvers" "$out/vmlinux.symvers"
cp "$out/.config" "$work/config.baseline"
cp "$out/vmlinux.symvers" "$work/symvers.baseline"
cp "$out/include/config/kernel.release" "$work/release.baseline"
grep -Fq 'tb371fc-splash-sample.o' "$src/init/Makefile"
cd "$src"
git apply --check "$patch"
git apply "$patch"
make -C "$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j8 Image
cmp "$work/config.baseline" "$out/.config"
cmp "$work/release.baseline" "$out/include/config/kernel.release"
diff -u <(sort "$work/symvers.baseline") <(sort "$out/vmlinux.symvers")
grep -aFq tb371fc-usb-adb "$out/arch/arm64/boot/Image"
grep -aFq tb371fc_adb_keepawake "$out/arch/arm64/boot/Image"
grep -aFq TB371FC_SPLASH_EARLY "$out/arch/arm64/boot/Image"
install -m0644 "$out/arch/arm64/boot/Image" "$work/Image"
NS
gzip -n -6 -c "$work/Image" > "$work/Image.gz"
gzip -dc "$work/Image.gz" | cmp - "$work/Image"
sha256sum "$work/Image" "$work/Image.gz"
echo "R3_IMAGE_VERIFIED $work/Image.gz"
