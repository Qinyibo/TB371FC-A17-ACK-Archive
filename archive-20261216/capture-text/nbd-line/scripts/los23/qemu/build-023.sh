#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
s=$(readlink kernel-virtio/source)
kmake=(make -C "$s" O="$PWD/kernel-virtio" ARCH=arm64 LLVM=-21)
"${kmake[@]}" olddefconfig
cp kernel-virtio/.config kernel-023.config
"${kmake[@]}" -j 36 Image
cp kernel-virtio/arch/arm64/boot/Image Image-023
