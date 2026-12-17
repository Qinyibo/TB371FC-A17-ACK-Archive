#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base=../../android16-firststage-device01-73193d6
cp --reflink=auto --sparse=always "$base"/los-input/extracted/*.img system.raw
printf '%s\n' '/dev/block/loop2 /data ext4 noatime,nosuid,nodev latemount,wait' > fstab.data
cat > init.native.rc <<'RC'
on late-fs
    mount_all /fstab.tb371fc --late

on property:sys.boot_completed=1
    write /dev/kmsg "TB371FC_NATIVE_SYS_BOOT_COMPLETED=1"
RC
cat > edit-system.debugfs <<'DEBUGFS'
write fstab.data /fstab.tb371fc
ea_set /fstab.tb371fc security.selinux u:object_r:rootfs:s0
write init.native.rc /system/etc/init/init.tb371fc-native.rc
ea_set /system/etc/init/init.tb371fc-native.rc security.selinux u:object_r:system_file:s0
rm /system/etc/init/vndk.rc
write ../vndk-qemu.rc /system/etc/init/vndk.rc
ea_set /system/etc/init/vndk.rc security.selinux u:object_r:system_file:s0
DEBUGFS
debugfs -w -f edit-system.debugfs system.raw > edit-system.log 2>&1
debugfs -R 'cat /fstab.tb371fc' system.raw
debugfs -R 'cat /system/etc/init/init.tb371fc-native.rc' system.raw
ln "$base/vendor-b-audit/vendor-b-final-erofs.img" vendor.raw
truncate -s 2G data.raw
mkfs.ext4 -F -q -m 0 -L TB371FC_DATA data.raw
sha256sum system.raw vendor.raw data.raw > images.sha256
for name in system vendor data; do
    gzip -n -1 -c "$name.raw" > "$name.gz"
done
sha256sum system.gz vendor.gz data.gz > transport.sha256
wc -c system.gz vendor.gz data.gz > transport.sizes
