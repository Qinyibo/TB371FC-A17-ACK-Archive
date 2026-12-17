#!/usr/bin/env bash
set -euo pipefail
cd /root/ms/src/techpack/display/msm
sed -n '2097,2139p' sde/sde_plane.c
sed -n '750,810p' sde/sde_hw_sspp.c
grep -n -E 'SSPP_SRC_(ADDR|STRIDE|FORMAT|SIZE)|^#define SDE_DEBUG' sde/sde_hw_sspp.c sde/sde_dbg.h sde/sde_kms.h
