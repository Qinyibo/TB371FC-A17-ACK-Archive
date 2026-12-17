#!/usr/bin/env bash
set -euo pipefail
w=/var/tmp/tb371fc-rc12-pm8150b.iRe75C/root
strings -a "$w/bin/tb371fc-android-guard" | grep -E '^/|^TB371|prepare-persistent|handoff' | grep -E 'fstab|mount|^/init|^/dev|^/system|^/metadata|userdata|postinstall|bootdevice|^TB371' | head -n 130
ls -l "$w/bin" | grep -E 'init|uevent|guard'
cat "$w/fstab.tb371fc"
