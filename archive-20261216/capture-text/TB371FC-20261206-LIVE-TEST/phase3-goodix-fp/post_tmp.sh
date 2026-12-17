#!/system/bin/sh
echo "=== DT goodix_fp ==="
ls -la /proc/device-tree/goodix_fp /proc/device-tree/soc@0/rsc@18200000/regulators-1/ldo11 2>&1
echo "=== LOGCAT goodix/fps/qsee ==="
logcat -d | grep -iE "goodix|fps|gf_|qsee" | tail -n 40 || true