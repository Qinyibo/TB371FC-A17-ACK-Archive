#!/system/bin/sh
# Step 3 (Opt-in Bench): Load 6.18.65 Goodix FP driver & run /dev/goodix_fp + Netlink IRQ bench
# Prerequisite: Boot with dtbo/merged-goodix-fp.dtb (or apply dtbo/goodix-fp-bench.dtbo).
# Mode:
#   03_bench_goodix_fp.sh dry   -> loads with dry_run=1 (safe DT/GPIO parse check without regulator enable / reset)
#   03_bench_goodix_fp.sh live  -> loads with dry_run=0 and runs /data/local/tmp/tb371fc-bio/bin/goodix_fp_bench for 8s
set -eu

MODE="${1:-dry}"
DIR="${2:-/data/local/tmp/tb371fc-bio}"
KO="$DIR/modules/tb371fc_goodix_fp.ko"
BENCH="$DIR/bin/goodix_fp_bench"

[ -f "$KO" ] || { echo "Missing $KO" >&2; exit 2; }
if [ ! -e /proc/device-tree/goodix_fp ]; then
  echo "ERROR: /proc/device-tree/goodix_fp missing! Boot merged-goodix-fp.dtb or apply goodix-fp-bench.dtbo first." >&2
  exit 3
fi

if lsmod | grep -q '^tb371fc_goodix_fp '; then
  rmmod tb371fc_goodix_fp
fi

dmesg -c >/dev/null 2>&1 || true
case "$MODE" in
  dry)
    echo "Loading tb371fc_goodix_fp.ko dry_run=1 ..."
    insmod "$KO" dry_run=1
    sleep 1
    dmesg | grep -iE 'goodix|gf_|ldo11|l11c' || dmesg | tail -n 25
    ls -lZ /dev/goodix_fp || true
    rmmod tb371fc_goodix_fp
    echo "GOODIX_FP_DRY_RUN_COMPLETE"
    ;;
  live)
    [ -x "$BENCH" ] || { chmod +x "$BENCH"; }
    echo "Loading tb371fc_goodix_fp.ko dry_run=0 ..."
    insmod "$KO" dry_run=0
    sleep 1
    dmesg | grep -iE 'goodix|gf_|ldo11|l11c' || dmesg | tail -n 25
    ls -lZ /dev/goodix_fp
    echo "Running goodix_fp_bench (touch the fingerprint sensor multiple times during the 8s window)..."
    "$BENCH" 8 1
    dmesg | grep -iE 'goodix|gf_' | tail -n 20 || true
    rmmod tb371fc_goodix_fp
    echo "GOODIX_FP_LIVE_BENCH_COMPLETE"
    ;;
  *)
    echo "Usage: $0 [dry|live] [dir]" >&2
    exit 1
    ;;
esac
