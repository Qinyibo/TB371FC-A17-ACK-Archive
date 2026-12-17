#!/usr/bin/env bash
set -euo pipefail
cd /root/ms/src/techpack/display/msm
sed -n '770,807p;2555,2609p;3435,3486p' sde/sde_kms.c
grep -n -E 'validate_src_addr|_sspp_get.*(addr|rect|format)|get_sourceaddress' sde/sde_plane.c sde/sde_hw_sspp.c sde/sde_hw_sspp.h
