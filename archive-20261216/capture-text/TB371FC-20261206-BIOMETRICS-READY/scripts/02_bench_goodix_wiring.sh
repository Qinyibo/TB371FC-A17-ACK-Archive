#!/system/bin/sh
# Step 2 (Opt-in Bench): Load Goodix wiring diag module (safe hardware power/GPIO/IRQ check)
# Prerequisite: Boot with DTBO dtbo/goodix-wiring-diag.dtbo (or dtbo/merged-wiring-diag.dtb) so /goodix-wiring-diag & vreg_l11c_3p3 exist.
set -eu

DIR="${1:-/data/local/tmp/tb371fc-bio}"
KO="$DIR/modules/tb371fc_goodix_wiring_diag.ko"

[ -f "$KO" ] || { echo "Missing $KO (push D:/capture/TB371FC-20261206-BIOMETRICS-READY to $DIR first)" >&2; exit 2; }
if [ ! -e /proc/device-tree/goodix-wiring-diag ]; then
  echo "ERROR: /proc/device-tree/goodix-wiring-diag missing! Boot merged-wiring-diag.dtb or apply goodix-wiring-diag.dtbo first." >&2
  exit 3
fi

dmesg -c >/dev/null 2>&1 || true
echo "Loading tb371fc_goodix_wiring_diag.ko with enable=1 ..."
insmod "$KO" enable=1
sleep 1
dmesg | grep -iE 'goodix|wiring|l11c|gpio' || dmesg | tail -n 30

echo "=== sysfs module params & debug/gpio ==="
ls -la /sys/module/tb371fc_goodix_wiring_diag/parameters/ 2>/dev/null || true
cat /sys/kernel/debug/gpio 2>/dev/null | grep -Ei 'gpio-23|gpio-85|goodix' || true

echo "Now touch the power-button fingerprint sensor for 3 seconds if wiring IRQ test is supported, then press Enter or wait..."
sleep 3
dmesg | grep -iE 'goodix|wiring|irq' | tail -n 20 || true

echo "Unloading diagnostic module cleanly..."
rmmod tb371fc_goodix_wiring_diag
echo "WIRING_BENCH_COMPLETE"
