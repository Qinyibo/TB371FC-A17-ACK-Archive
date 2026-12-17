set -eu
p=/mnt/aosp17/aosp17-qpr2-work/out/target/product/tb371fc
command -v matchpathcon
matchpathcon --help
ls -l "$p/vendor/etc/selinux/vendor_file_contexts" "$p/system/etc/selinux/plat_file_contexts"
