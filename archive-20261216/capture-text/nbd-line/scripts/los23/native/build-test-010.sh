#!/usr/bin/env bash
set -euo pipefail
parent=$(realpath "${1:?supply the run directory containing native-test-006 and native-test-009}")
vendor=$(realpath "${2:?supply the verified software HAL vendor.raw}")
candidate=${3:-native-test-010}
case "$candidate" in ""|*[!a-zA-Z0-9_-]*) exit 2 ;; esac
cd "$parent"
mkdir "$candidate"
cd "$candidate"
cp ../native-test-009/{build-native-023.sh,sparse.c,fstab.first,start-native.sh,guard.c} .
base=../native-test-006
(cd "$base" && sha256sum -c images.sha256 && sha256sum -c transport.sha256)
ln "$base"/{system.raw,system.gz,data.raw,data.gz} .
ln "$vendor" vendor.raw
gzip -n -1 -c vendor.raw > vendor.gz
sha256sum system.raw vendor.raw data.raw > images.sha256
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
bash build-native-023.sh
for component in Image board.dtb cmdline; do
    cmp "payload/$component" "../native-test-009/payload/$component"
done
cmp transfer-023/kernel-023.config ../native-test-009/transfer-023/kernel-023.config
