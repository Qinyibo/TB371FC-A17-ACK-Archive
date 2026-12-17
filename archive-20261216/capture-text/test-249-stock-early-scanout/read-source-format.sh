#!/usr/bin/env bash
set -euo pipefail
cd /root/ms/src/techpack/display/msm
sed -n '297,405p;631,672p' sde/sde_hw_sspp.c
grep -n -m 4 -e SDE_ROTATION_90 -e DRM_FORMAT_XRGB8888 -e DRM_FORMAT_ABGR8888 sde/sde_formats.c || :
