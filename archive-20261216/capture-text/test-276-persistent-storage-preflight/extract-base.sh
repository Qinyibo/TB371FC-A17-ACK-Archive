set -euo pipefail
out=/mnt/d/capture/test-276-persistent-storage-preflight
mk=/var/tmp/tb371fc-ack16-6.12.96/tools/mkbootimg
src=/mnt/d/capture/test-273-ack-android-ordinary-boot/test-273-normal-android.img
printf '%s  %s\n' 1346ca68f73ca231878100f24a6b1c24f232b3dbc773af6fe36abda257d90889 "$src" | sha256sum -c
work=$(mktemp -d /var/tmp/tb371fc-persistent-data.XXXXXX)
printf '%s\n' "$work" > "$out/wsl-workspace.txt"
python3 -B "$mk/unpack_bootimg.py" --boot_img "$src" --out "$work/parts" > "$out/boot-header.txt"
mkdir "$work/ramdisk" "$work/vendor"
(cd "$work/ramdisk"; gzip -dc "$work/parts/ramdisk" | cpio --quiet -idm --no-absolute-filenames)
file "$work/ramdisk/init"
install -m 0644 "$work/ramdisk/init" "$out/init.before"
find "$work/ramdisk" -maxdepth 2 -type f -iname '*fstab*' -printf '%P\n' | sort > "$out/fstab-in-ramdisk.txt"
mount -t erofs -o ro,loop "$work/ramdisk/bin/vendor-overlay.erofs" "$work/vendor"
trap 'umount "$work/vendor"' EXIT
find "$work/vendor" -type f -iname '*fstab*' -printf '%P\n' | sort > "$out/fstab-in-vendor-overlay.txt"
install -m 0644 "$work/vendor/etc/fstab.tb371fc" "$out/fstab.vendor.before"
install -m 0644 "$work/vendor/bin/tb371fc-autoconfig.sh" "$out/tb371fc-autoconfig.before"
fdtget -ts "$work/parts/dtb" /firmware/android/fstab/metadata dev fsmgr_flags || true
