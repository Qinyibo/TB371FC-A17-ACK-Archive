#!/usr/bin/env bash
set -euo pipefail
out=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
src=$(readlink -f "$out/source")
capture=/mnt/d/capture/test-251-ack-splash-read
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
base=/mnt/d/capture/test-250-splash-memory-reservation/test-250-recovery.img
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
export KBUILD_BUILD_USER=tb371fc KBUILD_BUILD_HOST=ack-native
work=$(mktemp -d /var/tmp/tb371fc-251-splash.XXXXXX)
cd "$work"
printf 'ext4 isolation: %s\n' "$work"
printf '%s  %s\n' 3215747fec8911ccdc41e29af8d6bb0df7dedae1675b2b39dc01ce2f6bcaf1cb "$base" | sha256sum -c
python3 -B "$mk/unpack_bootimg.py" --boot_img "$base" --out old > before.header
gzip -dc old/kernel | cmp - "$out/arch/arm64/boot/Image"
cp "$out/.config" config.original
cp "$out/Module.symvers" symvers.original
for tree in source objects; do
    mkdir -p "$work/$tree"/{lower,upper,work}
done
unshare --mount --propagation private bash -s -- "$src" "$out" "$capture" "$work" <<'NS'
set -euo pipefail
src=$1
out=$2
capture=$3
work=$4
for tree in source objects; do
    if [[ $tree == source ]]; then target=$src; else target=$out; fi
    mount --bind "$target" "$work/$tree/lower"
    mount -o remount,bind,ro "$work/$tree/lower"
    mount -t overlay overlay -o "lowerdir=$work/$tree/lower,upperdir=$work/$tree/upper,workdir=$work/$tree/work" "$target"
done
install -m0644 "$capture/tb371fc-splash-sample.c" "$src/init/"
printf '\nobj-y += tb371fc-splash-sample.o\n' >> "$src/init/Makefile"
make -C "$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j6 Image
cmp "$work/config.original" "$out/.config"
diff -u <(sort "$work/symvers.original") <(sort "$out/Module.symvers")
grep -aFq TB371FC_SPLASH_EARLY "$out/arch/arm64/boot/Image"
install -m0644 "$out/arch/arm64/boot/Image" "$work/Image"
NS
gzip -n -6 -c Image > Image.gz
test "$(fdtget -tx old/dtb /reserved-memory/boot-splash@9c000000 reg)" = "0 9c000000 0 2300000"
cmdline=$(sed -n 's/^command line args: //p' before.header)
python3 -B "$mk/mkbootimg.py" --header_version 2 --pagesize 4096 --base 0 \
    --kernel_offset 0x8000 --ramdisk_offset 0x1000000 --second_offset 0 \
    --tags_offset 0x100 --dtb_offset 0x1f00000 --os_version 99.87.36 --os_patch_level 2099-12 \
    --kernel Image.gz --dtb old/dtb --ramdisk old/ramdisk --cmdline "$cmdline" --output test-251.img
python3 -B "$mk/unpack_bootimg.py" --boot_img test-251.img --out new > after.header
diff -u <(sed '/^kernel_size:/d' before.header) <(sed '/^kernel_size:/d' after.header)
cmp old/ramdisk new/ramdisk
cmp old/dtb new/dtb
gzip -dc new/kernel | cmp - Image
test "$(stat -c %s test-251.img)" -lt 104857600
install -m0644 Image test-251.img before.header after.header "$capture/"
(cd "$capture"; sha256sum Image test-251.img > SHA256SUMS; sha256sum -c SHA256SUMS; cat SHA256SUMS)
