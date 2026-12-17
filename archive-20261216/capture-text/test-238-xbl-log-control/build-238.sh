#!/bin/bash
set -euo pipefail
w=/var/tmp/tb371fc-238.Ahrf7L
d=/mnt/d/capture/test-238-xbl-log-control
out=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
export PATH="/var/tmp/tb371fc-ack17-lts-c22205f/clang-r596125/bin:$PATH"
mkdir -p "$w/mod"
install -m0644 "$d/Kbuild" "$d/tb371fc-xbl-log.c" "$w/mod/"
clang --version | head -1
make -C "$out" M="$w/mod" ARCH=arm64 LLVM=1 LLVM_IAS=1 W=1 CFLAGS_MODULE=-Werror modules
m="$w/mod/tb371fc-xbl-log.ko"
modinfo "$m"
modprobe --show-modversions "$m" > "$w/mod.versions"
test -s "$w/mod.versions"
awk 'NR==FNR {ver[$2]=$1; next} ver[$2]!=$1 { print "version mismatch", $0; bad=1 } END {exit bad}' "$out/Module.symvers" "$w/mod.versions"
sha256sum "$m"
sed 's/\r$//' "$d/pack-238.sh" | bash
