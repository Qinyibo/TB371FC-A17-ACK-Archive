#!/usr/bin/env bash
set -euo pipefail

inputs=$(cd -- "$(dirname -- "$0")" && pwd)
kernel=/var/tmp/tb371fc-sync-1207-build/src
touch_path=drivers/input/touchscreen/nt36523/nt36xxx.c
backlight_path=drivers/video/backlight/tb371fc-ktz8866.c
dp_path=drivers/usb/typec/mux/ps5169.c
dpu_path=drivers/gpu/drm/msm/disp/dpu1/catalog/dpu_6_0_sm8250.h
stage=$(mktemp -d /var/tmp/tb371fc-batch3-driver-preflight.XXXXXX)
printf 'stage=%s\n' "$stage"
for path in "$touch_path" "$backlight_path" "$dp_path" "$dpu_path"; do
    if test -f "$kernel/$path"; then
        install -D -m 0644 "$kernel/$path" "$stage/$path"
        sha256sum "$stage/$path"
    else
        printf 'Source missing in extracted tree: %s\n' "$path"
    fi
done

apply_patch_or_report() {
    local change="$1"
    printf '\n%s\n' "$change"
    if git -C "$stage" apply --check "$inputs/$change"; then
        git -C "$stage" apply "$inputs/$change"
        printf 'APPLIED\n'
    elif git -C "$stage" apply --reverse --check "$inputs/$change"; then
        printf 'ALREADY PRESENT\n'
    else
        printf 'INPUT NEEDS REBASE\n'
        return 1
    fi
}

failures=0
for change in patches/touch/0002-input-nt36523-bound-spi-transfers.patch \
    patches/display/0007-backlight-ktz8866-preserve-android-interface.patch \
    patches/display/0008-backlight-ktz8866-skip-unchanged-brightness.patch \
    patches/peripherals/0006-usb-typec-ps5169-propagate-i2c-errors.patch \
    patches/tb371fc/0014-drm-msm-dpu-raise-sm8250-max-bw-high-for-144hz.patch; do
    if ! apply_patch_or_report "$change"; then
        failures=$((failures + 1))
    fi
done
printf 'Unresolved inputs: %s\n' "$failures"
test "$failures" -eq 0
