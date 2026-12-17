#!/usr/bin/env bash
# M1: replace the single disabled thermal HAL in the verified AIDL vendor.
set -euo pipefail
test "$#" = 4
src=$(dirname "$(realpath "$0")")
base=$(realpath "$1")
binary=$(realpath "$2")
audit=$(realpath "$3")
mkdir "$4"
cd "$4"
sha256sum -c <<SUM
4cb83a37125a94c56c31a08ca86378552d1b35e3e9262b6fd4684a76dcbfa573  $base
937d8f5ac3c9c58474acab56fc745f838decc7d10a7f32f4942722438e1ddfc7  $binary
SUM
host_init_verifier "$src/thermal.rc"
assemble_vintf -i "$src/thermal.xml" -o assembled.xml
mkdir -p orig/vendor stage/vendor check/vendor
mount -t erofs -o loop,ro "$base" orig/vendor
trap 'umount orig/vendor' EXIT
sha256sum -c <<SUM
3a09dffee326a714d3789678a65daf6c6e8bfe0859b3844cd19b6c9e243a01f4  orig/vendor/bin/hw/android.hardware.thermal@2.0-service.qti
067e621c0549eb1eb1943af61d592b428ddef36ede1cb3019713c4af286c51af  orig/vendor/etc/init/android.hardware.thermal@2.0-service.qti.rc
082f0938982f7971b857bf82ab343195be34a4b05b0ec8c81f8f41e47f34061f  orig/vendor/etc/selinux/vendor_file_contexts
SUM
cp -a orig/vendor/. stage/vendor/
python3 "$src/thermal-delta.py" stage "$src" "$binary"
python3 "$audit" stage/vendor
mkfs.erofs -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor vendor-thermal.img stage/vendor > mkfs.log
test "$(stat -c %s vendor-thermal.img)" -le 580661248
fsck.erofs vendor-thermal.img
mount -t erofs -o loop,ro vendor-thermal.img check/vendor
trap 'umount check/vendor; umount orig/vendor' EXIT
python3 "$audit" check/vendor
python3 "$src/thermal-delta.py" verify "$src" "$binary"
stat -c '%s bytes' vendor-thermal.img
sha256sum vendor-thermal.img
