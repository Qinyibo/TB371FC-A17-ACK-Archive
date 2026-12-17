set -eu
cd /mnt/aosp17/aosp17-qpr2-work
c=prebuilts/clang/host/linux-x86/clang-r596125/bin/clang++
"$c" --target=aarch64-linux-android37 -print-libgcc-file-name
find prebuilts/clang/host/linux-x86/clang-r596125 -name '*builtins*aarch64*' -print
ls -ld /var/tmp/vendor_new
for f in /var/tmp/vendor_new /var/tmp/vendor_new/etc/wifi/vendor_hals /var/tmp/vendor_new/lib64/a17-hals; do
  echo "$f"
  getfattr -h -n security.selinux "$f"
done
