#!/usr/bin/env bash
set -euo pipefail
w=/var/tmp/tb371fc-rc12-pm8150b.iRe75C/root
file "$w/bin/tb371fc-android-guard"
grep -nE '^\s*[^#].*(postinstall|first_stage|switch_root|exec |prepare-persistent|overlay|force_normal_boot|bootdevice)' "$w/bin/tb371fc-android-guard" | head -n 55
ls -l "$w/init"* "$w/system/bin/init"
