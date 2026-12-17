set -euo pipefail
out=/mnt/d/capture/test-276-persistent-storage-preflight
base=$(cat "$out/wsl-workspace.txt")
work=$(mktemp -d /var/tmp/tb371fc-storage-stage-check.XXXXXX)
mkdir "$work/donor"
mount -t erofs -o ro,loop "$base/ramdisk/bin/vendor-overlay.erofs" "$work/donor"
trap 'umount "$work/donor"' EXIT
for variant in initialize normal; do
    mkdir "$work/$variant"
    cp -a "$work/donor/." "$work/$variant/"
    python3 -B "$out/stage-storage.py" "$base/ramdisk" "$work/$variant" "$work/$variant-ramdisk" "$variant"
    sh -n "$work/$variant-ramdisk/init"
    sh -n "$work/$variant/bin/tb371fc-autoconfig.sh"
    test "$work/$variant/etc/fstab.tb371fc" -ef "$work/$variant/etc/fstab.qcom"
    echo "$variant"
    awk '$2=="/metadata"' "$work/$variant-ramdisk/fstab.tb371fc"
    awk '$2=="/data"' "$work/$variant/etc/fstab.tb371fc"
done
diff -u "$work/normal/etc/fstab.tb371fc" "$work/initialize/etc/fstab.tb371fc" || test "$?" -eq 1
