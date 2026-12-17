#!/system/bin/sh
echo "=== REGULATORS ==="
for p in /sys/class/regulator/regulator.*; do
  [ -e "$p/name" ] || continue
  n="$(cat "$p/name" 2>/dev/null || true)"
  case "$n" in *l11*|*bob*) echo "$p name=$n state=$(cat "$p/state" 2>/dev/null) uV=$(cat "$p/microvolts" 2>/dev/null)";; esac
done
echo "=== DISPLAY 144HZ CHECK ==="
cat /sys/class/drm/card0-DSI-1/modes 2>/dev/null || true
dumpsys display | grep -E "mActiveMode|SupportedModes|renderFrameRate|mDefaultDisplay|mBrightness|DisplayInfo" | head -n 35
echo "=== INPUT DEVICES ==="
cat /proc/bus/input/devices | grep -A 5 -iE "novatek|keyboard|goodix|hid-over-i2c" || true
echo "=== KEY DMESG ==="
dmesg | grep -iE "nvt|novatek|nt36523|l11c|ldo11|goodix|dwc3|venus|s5k4h7" | tail -n 55