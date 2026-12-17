#!/bin/bash
set -euo pipefail
system=/mnt/d/capture/test-182-ack-ufs-payloads/images/system.img
vendor=/mnt/d/capture/test-185-ack-ufs-data-preflight/vendor.img
work=$(mktemp -d /var/tmp/tb371fc-vold-default-fstab.XXXXXX)
mkdir "$work"/{system,vendor}
trap 'umount "$work/vendor"; umount "$work/system"; rmdir "$work"/{vendor,system} "$work"' EXIT
mount -o ro,loop -t erofs "$system" "$work/system"
mount -o ro,loop -t erofs "$vendor" "$work/vendor"
cd "$work"
find system vendor -maxdepth 4 -name 'fstab.*' -printf '%p %l\n'
printf '\nMeasured AOSP root configuration:\n'
stat -c '%a %u %g %n' system/fstab.tb371fc
cat system/fstab.tb371fc
grep -rHnE --include='*.rc' '^(import|[[:space:]]+mount_all).*(:?fstab|init\.(qcom|target)|ro.hardware)' \
    system/system/etc/init vendor/etc/init || true
grep -rhnE --include='*prop' --include='*prop.default' \
    '^ro\.(crypto\.metadata_init_delete_all_keys\.enabled|crypto\.dm_default_key\.options_format\.version|product\.first_api_level|board\.first_api_level|vendor\.api_level)' \
    system/system/etc system/system/build.prop vendor/etc vendor/build.prop || true
cd /
