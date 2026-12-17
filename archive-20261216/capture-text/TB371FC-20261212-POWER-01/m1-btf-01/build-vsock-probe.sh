#!/usr/bin/env bash
# Build the upstream vsock core alone against the deployed, read-only kernel output.
set -euo pipefail
test "$#" = 3
src=$(realpath "$1")
obj=$(realpath "$2")
dest=$(realpath -m "$3")
mkdir "$dest"
cd "$dest"
sha256sum -c <<SUM
39f5f63f31fc7793f939e05a8863ffd6e18ac2073d5f17b3d9ea9cd847faa76b  $obj/.config
4f9fce0d2684d09529758a3a1abcd8259b736ec23ec96984be08cbd8ad13bb87  $obj/arch/arm64/boot/Image.gz
SUM
cp -a "$src/net/vmw_vsock/." .
sha256sum Makefile *.c *.h > source.sha256
make -C "$src" O="$obj" M="$dest" ARCH=arm64 LLVM=1 CONFIG_VSOCKETS=m KCFLAGS=-Werror -j4 modules
test "$(modinfo -F name vsock.ko)" = vsock
test -z "$(modinfo -F depends vsock.ko)"
modinfo -F vermagic vsock.ko
modprobe --show-modversions ./vsock.ko > versions
python3 - "$obj/Module.symvers" <<'PY'
from pathlib import Path
import sys
def symbols(p):
    return {r.split()[1]:int(r.split()[0],16) for r in Path(p).read_text().splitlines()}
need,have=symbols("versions"),symbols(sys.argv[1])
if not need or not all(have.get(k)==v for k,v in need.items()):
    sys.exit("CRC mismatch")
print("Matching kernel symbol CRCs:",len(need))
PY
sha256sum vsock.ko
