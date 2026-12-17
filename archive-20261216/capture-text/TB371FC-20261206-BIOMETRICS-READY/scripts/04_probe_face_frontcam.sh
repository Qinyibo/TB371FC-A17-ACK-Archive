#!/system/bin/sh
# Step 4 (Read-only diagnostic): Inspect Front Camera (HI1339) & Face HAL readiness on live device
# Requires NO flash; verifies why android.hardware.biometrics.face cannot register yet.
set -eu

echo "=== PERMISSIONS & FEATURES CHECK ==="
ls -l /vendor/etc/permissions/*front* /vendor/etc/permissions/*face* /vendor/etc/permissions/*finger* 2>/dev/null || true
cat /vendor/etc/permissions/zz_tb371fc_unavailable_front.xml 2>/dev/null || true
pm list features 2>/dev/null | grep -Ei 'camera\.front|biometrics\.face|fingerprint' || true

echo "=== CAMERA PROVIDERS & NODES ==="
ls -la /dev/media* /dev/v4l-subdev* /dev/video* 2>/dev/null || true
for d in /sys/class/video4linux/*; do
  [ -e "$d/name" ] || continue
  printf '%s: %s\n' "$(basename "$d")" "$(cat "$d/name" 2>/dev/null || true)"
done
ls -ld /sys/bus/i2c/devices/*-0020 /sys/bus/i2c/devices/*-0010 /sys/bus/platform/devices/ac50000.cci /sys/bus/platform/devices/ac4f000.cci 2>/dev/null || true
dumpsys media.camera 2>/dev/null | grep -E 'Camera [0-9]|Facing|Number of camera devices' || true

echo "=== FACE STACK PRESENCE CHECK ==="
ls -la /vendor/etc/face3d /vendor/lib64/libface3d_dev.so /vendor/lib64/libmmcamera_faceproc*.so 2>/dev/null || true
ls -la /vendor/bin/hw/*face* /system/priv-app/*Face* /system_ext/priv-app/*Face* /product/priv-app/*Face* 2>/dev/null || echo "NO FaceAuth HAL/APK installed (expected on Vanilla LOS23)"
getprop | grep -iE 'face|biometric' | head -n 30 || true
