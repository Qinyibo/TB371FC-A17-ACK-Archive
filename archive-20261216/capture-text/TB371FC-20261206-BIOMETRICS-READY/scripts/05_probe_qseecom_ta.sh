#!/system/bin/sh
# Step 5 (Read-only QSEE/TZ probe): Query QSEE preloaded TA IDs via ACK qcom_scm_qseecom_app_get_id()
set -eu
DIR="${1:-/data/local/tmp/tb371fc-bio}"
KO="$DIR/modules/tb371fc_qseecom_probe.ko"
APP="${2:-}"

[ -f "$KO" ] || { echo "Missing $KO" >&2; exit 2; }
if lsmod | grep -q '^tb371fc_qseecom_probe '; then
  rmmod tb371fc_qseecom_probe
fi
dmesg -c >/dev/null 2>&1 || true
if [ -n "$APP" ]; then
  insmod "$KO" "app_name=$APP"
else
  insmod "$KO"
fi
dmesg | grep 'tb371fc_qseecom_probe' || dmesg | tail -n 15
rmmod tb371fc_qseecom_probe
