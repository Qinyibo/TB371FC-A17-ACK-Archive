#!/system/bin/sh
# Step 1 (Read-only): TB371FC live biometrics & QSEECOM & camera prerequisite snapshot
# Safe to run on any booted TB371FC Android/LineageOS 23 session. Does not write or insmod anything.
set -eu

compatible="$(tr '\000' '\n' < /proc/device-tree/compatible)"
case "$compatible" in
  *tb371fc*) ;;
  *) echo "Not a verified TB371FC board; stopping." >&2; exit 2 ;;
esac

echo "=== BOARD & KERNEL ==="
echo "boot_completed=$(getprop sys.boot_completed)"
echo "kernel=$(uname -r)"
echo "selinux=$(getenforce 2>/dev/null || true)"
echo "cmdline=$(cat /proc/cmdline)"

echo "=== REGULATORS & GPIO PINS ==="
for p in /sys/class/regulator/regulator.*; do
  [ -e "$p/name" ] || continue
  name="$(cat "$p/name" 2>/dev/null || true)"
  case "$name" in
    *l11*|*bob*|*l2c*|*l4c*|*l5c*)
      echo "$p name=$name state=$(cat "$p/state" 2>/dev/null || true) uV=$(cat "$p/microvolts" 2>/dev/null || true)"
      ;;
  esac
done
cat /sys/kernel/debug/gpio 2>/dev/null | grep -Ei 'gpio-23|gpio-85|gpio-92|gpio-95|goodix|pcie' || echo "debugfs/gpio not readable or no match"

echo "=== DT BIOMETRIC / CAMERA NODES ==="
for n in /proc/device-tree/goodix_fp /proc/device-tree/goodix-wiring-diag /proc/device-tree/soc@0/geniqup@9c0000/spi@990000 /proc/device-tree/soc@0/pcie@1c10000 /proc/device-tree/soc@0/cci@ac50000; do
  if [ -e "$n" ]; then
    echo "$n status=$(tr -d '\000' < "$n/status" 2>/dev/null || echo '<none>') compat=$(tr '\000' ',' < "$n/compatible" 2>/dev/null || echo '<none>')"
  else
    echo "$n ABSENT"
  fi
done

echo "=== SERVICES, NODES & FEATURES ==="
for p in init.svc.vendor.fps_hal init.svc.fps_hal init.svc.vendor.qseecomd init.svc.qseecomd init.svc.vendor.keymint-default init.svc.vendor.camera-provider-2-4; do
  printf '%s=%s\n' "$p" "$(getprop "$p")"
done
for f in /dev/goodix_fp /dev/qseecom /dev/tee0 /dev/teepriv0 /dev/video0 /dev/media0; do
  if [ -e "$f" ]; then ls -lZ "$f"; else printf '%s missing\n' "$f"; fi
done
pm list features 2>/dev/null | grep -Ei 'feature:android.hardware.(fingerprint|biometrics.face|camera)' || true
if command -v timeout >/dev/null 2>&1; then
  timeout 6 lshal --neat 2>/dev/null | grep -Ei 'fingerprint|face|qseecom|keymint|gatekeeper' || true
  timeout 6 service list 2>/dev/null | grep -Ei 'IFingerprint|IFace|IKeyMint|IGatekeeper|ICameraService' || true
fi
ls -la /vendor/firmware_mnt/image/goodix* 2>/dev/null || echo "no goodixfw in /vendor/firmware_mnt/image (or unmounted)"
