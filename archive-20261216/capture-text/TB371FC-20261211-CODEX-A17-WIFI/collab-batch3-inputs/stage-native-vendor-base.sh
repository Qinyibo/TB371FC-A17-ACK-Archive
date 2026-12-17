#!/usr/bin/env bash
set -euo pipefail

capture=/mnt/d/capture/TB371FC-20261211-CODEX-A17-WIFI
ramdisk=/var/tmp/tb371fc-a17-qs-boot.66pltp/root
base="$capture/vendor_a_RC19h-aidlwifi.img"
stage=$(mktemp -d /var/tmp/tb371fc-native-vendor.XXXXXX)
mkdir -p "$stage/vendor" "$stage/orig" "$stage/postinstall"
v="$stage/vendor"
o="$stage/postinstall"
printf 'vendor_stage=%s\n' "$v"
cleanup() {
    if mountpoint -q "$o"; then umount "$o"; fi
    if mountpoint -q "$stage/orig"; then umount "$stage/orig"; fi
}
trap cleanup EXIT

printf '%s  %s\n' f06f4f3c61c025e851fd5816414cb77965f112780fb96c8cc6547633c5a5471c "$base" | sha256sum -c
mount -t erofs -o loop,ro "$base" "$stage/orig"
mount -t erofs -o loop,ro "$ramdisk/bin/vendor-overlay.erofs" "$o"
cp -a "$stage/orig/." "$v"

for path in lib/egl/libEGL_mesa.so lib/egl/libGLESv2_mesa.so lib/egl/libgallium_dri.so \
    lib/libgallium_dri.so lib64/egl/libEGL_mesa.so; do
    test -f "$o/$path"
    cp -a --remove-destination "$o/$path" "$v/$path"
    printf 'migrated %s\n' "$path"
done

printf '%s  %s\n' \
    7c662dc9ccec340a0ccb08af87e64e22c261d860b666cfef05db24f0386916e7 "$o/lib/hw/vulkan.freedreno.so" \
    ef668c83ccd08382de2640b08507a8a823823b919ef2a13cb619e995ccfbd416 "$o/lib64/hw/vulkan.freedreno.so" | sha256sum -c
for libdir in lib lib64; do
    rm -- "$v/$libdir/hw/vulkan.adreno.so"
    install -m 0644 -T "$o/$libdir/hw/vulkan.freedreno.so" "$v/$libdir/hw/vulkan.freedreno.so"
    printf 'installed %s/hw/vulkan.freedreno.so and removed the legacy adreno name\n' "$libdir"
done

for path in bin/tb371fc-autoconfig.sh etc/init/tb371fc-autoconfig.rc \
    bin/hw/android.hardware.bluetooth-service.btlinux etc/init/android.hardware.bluetooth-service.btlinux.rc; do
    rm -- "$v/$path"
    printf 'removed %s\n' "$path"
done
test -f "$v/bin/hw/android.hardware.bluetooth@1.0-service.btlinux"
grep -F 'service vendor.tb371fc-bluetooth /vendor/bin/hw/android.hardware.bluetooth@1.0-service.btlinux' \
    "$v/etc/init/init.tb371fc.bluetooth.rc"

python3 - "$v" <<'PY'
import re
import sys
from pathlib import Path

base = Path(sys.argv[1])
target = base / 'etc/init/hw/init.target.rc'
text = target.read_text()
old = '    setprop vendor.usb.controller a600000.dwc3\n'
if text.count(old) != 1 or 'symlink /dev/block/platform/soc@0/1d84000.ufshc ' not in text:
    raise SystemExit('Unexpected USB or UFS source configuration')
text = text.replace(old, '    setprop vendor.usb.controller a600000.usb\n')
text = re.sub(r'^    (?:insmod /vendor/lib/modules/audio_|exec .* /vendor/bin/modprobe .* audio_).*\n', '',
              text, flags=re.MULTILINE)
target.write_text(text)

adsp = base / 'etc/init/init.tb371fc.adsp.rc'
text = adsp.read_text()
line = '    exec u:r:su:s0 root root -- /vendor/bin/sh -c '
lines = text.splitlines(keepends=True)
matches = [i for i, value in enumerate(lines) if value.startswith(line) and 'sns_reg_rw' in value]
if len(matches) != 1:
    raise SystemExit('Unexpected sensor registry copy source')
lines[matches[0]] = ('    exec u:r:su:s0 root root -- /vendor/bin/toybox_vendor cp -a '
                     '/mnt/vendor/persist/sensors/registry/. /dev/sns_reg_rw/\n')
adsp.write_text(''.join(lines))
PY

for path in etc/fstab.tb371fc etc/fstab.qcom; do cmp "$stage/orig/$path" "$v/$path"; done
printf 'Stage ready for native audio and Codec2 files, and then VINTF, ELF and EROFS checks.\n'
