#!/usr/bin/env bash
set -euo pipefail
src=/var/tmp/tb371fc-222-fbe-quota.kgMWlt/source
work=$(mktemp -d /var/tmp/tb371fc-248-drm.XXXXXX)
for name in drm.h drm_mode.h; do
    test -s "$src/include/uapi/drm/$name"
done
make -s -C "$src" O="$work" ARCH=arm64 headers_install INSTALL_HDR_PATH="$work/uapi"
test -s "$work/uapi/include/drm/drm.h"
printf '%s\n' "$work" > /mnt/d/capture/test-248-stock-splash-observability/uapi-work-path
