set -euo pipefail
s=/var/tmp/tb371fc-ack-dsi-150s.DcU43w/stage1/payload
gzip -dc "$s/initramfs.cpio.gz" | cpio --quiet -i --to-stdout fstab.tb371fc
fdtget -l "$s/board.dtb" /firmware/android/fstab
for n in system vendor data; do
  fdtget -p "$s/board.dtb" "/firmware/android/fstab/$n" || :
done
cat /var/tmp/tb371fc-ack-ufs-readonly.zdg6qL/inputs/init | tail -25
