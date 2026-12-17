#!/bin/bash
set -euo pipefail
export PATH=/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH
src=/var/tmp/ack-61865-build/src/kernel_common-c22205f6c5bc5c483d45ffd8d39340a505976a2a
out=/var/tmp/tb371fc-ack-ufs-fbe.JCvGna
make -s -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 -j4 drivers/md/dm-default-key.o block/blk-crypto-fallback.o fs/f2fs/xattr.o
for file in drivers/md/dm-default-key.o block/blk-crypto-fallback.o fs/f2fs/xattr.o; do
    test -s "$out/$file"
    file "$out/$file"
    (cd "$out"; sha256sum "$file")
done

