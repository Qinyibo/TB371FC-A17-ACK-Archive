#!/usr/bin/env bash
# M1: replace the single legacy Type-C control HAL in the verified AIDL vendor.
set -euo pipefail
test "$#" = 4
src=$(dirname "$(realpath "$0")")
base=$(realpath "$1")
binary=$(realpath "$2")
audit=$(realpath "$3")
mkdir "$4"
cd "$4"
sha256sum -c <<SUM
735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c  $base
ef0217388e096c4b810033be16a3b69e0ac257bbf891bb96bceadf816f07027e  $binary
SUM
host_init_verifier "$src/usb.rc"
assemble_vintf -i "$src/usb.xml" -o assembled.xml
mkdir -p orig/vendor stage/vendor check/vendor
mount -t erofs -o loop,ro "$base" orig/vendor
trap 'umount orig/vendor' EXIT
sha256sum -c <<SUM
17950dedbe1e45c2e5151820de3c6b3fa0bc0cee60bb948369ab817380fcbeb6  orig/vendor/bin/hw/android.hardware.usb@1.2-service-qti
1623f94335767da270a7d43dd781a4ba0a9815b8ed89096633a69b22682c3eda  orig/vendor/etc/init/android.hardware.usb@1.2-service-qti.rc
6884f2a628b1c03974ec4d70f00b9193dd82bd8f0367b2c68142672818a3114f  orig/vendor/etc/selinux/vendor_file_contexts
SUM
cp -a orig/vendor/. stage/vendor/
python3 "$src/usb-delta.py" stage "$src" "$binary"
python3 "$audit" stage/vendor
mkfs.erofs -zlz4hc -U 37aa4355-cdd5-4b8a-8d8c-6e4d62e05d5f -T 1230768000 --mount-point=/vendor vendor-usb.img stage/vendor > mkfs.log
test "$(stat -c %s vendor-usb.img)" -le 580661248
fsck.erofs vendor-usb.img
mount -t erofs -o loop,ro vendor-usb.img check/vendor
trap 'umount check/vendor; umount orig/vendor' EXIT
python3 "$audit" check/vendor
python3 "$src/usb-delta.py" verify "$src" "$binary"
stat -c '%s bytes' vendor-usb.img
sha256sum vendor-usb.img
