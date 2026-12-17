set -eu
o=/var/tmp/tb371fc-222-fbe-quota.kgMWlt
src="$(readlink -f "$o/source")"
grep -n -A38 -B12 'kernel_read_file_from_path_initns' "$src/drivers/base/firmware_loader/main.c"
grep -n -A36 -B6 'kernel_read_file_from_path_initns' "$src/fs/kernel_read_file.c"
grep -n -E 'switch_root|pivot_root|mount.*newroot|mount.*system|\.firmware' /mnt/d/capture/test-276-persistent-storage-preflight/init.before | tail -n 23
