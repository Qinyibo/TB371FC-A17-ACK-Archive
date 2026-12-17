#!/usr/bin/env bash
set -euo pipefail
o=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
src="$(readlink -f "$o/source")"
d=/mnt/d/capture/test-263-start-kernel-marker
export PATH="/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH"
if [[ ${TB371FC_263_BUILD_NS:-} != 1 ]]; then
    exec unshare -m -- env TB371FC_263_BUILD_NS=1 bash "$0" "$@"
fi

case "${1:-}" in
    baseline|0|4) ;;
    *) printf 'usage: %s baseline|0|4\n' "$0" >&2; exit 2 ;;
esac
mount --make-rprivate /
w="$(mktemp -d /var/tmp/tb371fc-263-build.XXXXXX)"
printf '%s\n' "$w"
for tree in source objects; do
    mkdir -p "$w/$tree"/{lower,upper,work}
done
mount --bind "$src" "$w/source/lower"
mount --bind "$o" "$w/objects/lower"
mount -t overlay overlay -o "lowerdir=$w/source/lower,upperdir=$w/source/upper,workdir=$w/source/work" "$src"
mount -t overlay overlay -o "lowerdir=$w/objects/lower,upperdir=$w/objects/upper,workdir=$w/objects/work" "$o"
trap 'umount "$o"; umount "$src"; umount "$w/objects/lower"; umount "$w/source/lower"' EXIT

if [[ $1 == baseline ]]; then
    sha256sum "$o/arch/arm64/boot/Image"
    cmp "$o/arch/arm64/kernel/head.o" "$w/objects/lower/arch/arm64/kernel/head.o"
    make -C "$o" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j4 arch/arm64/kernel/head.o
    sha256sum "$o/arch/arm64/kernel/head.o" "$w/objects/lower/arch/arm64/kernel/head.o"
    exit
fi

install -m0644 "$d/head.S" "$src/arch/arm64/kernel/head.S"
printf '\nAFLAGS_head.o += -DTB371FC_ENTRY_DELAY_SECONDS=%s\n' "$1" >> "$src/arch/arm64/kernel/Makefile"
export KBUILD_BUILD_USER=tb371fc
export KBUILD_BUILD_HOST=ack-native
make -C "$o" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j6 "${TB371FC_263_TARGET:-Image}"
mkdir -p "$d/seconds-$1"
install -m0644 "$o/arch/arm64/kernel/head.o" "$d/seconds-$1/"
llvm-objdump -D -j .idmap.text "$o/arch/arm64/kernel/head.o" > "$d/seconds-$1/entry.o.dis"
if [[ ${TB371FC_263_TARGET:-Image} == Image ]]; then
    install -m0644 "$o/arch/arm64/boot/Image" "$o/System.map" "$o/.config" "$o/Module.symvers" "$d/seconds-$1/"
    llvm-objdump -d --disassemble-symbols=__primary_switched "$o/vmlinux" > "$d/seconds-$1/entry.dis"
fi
