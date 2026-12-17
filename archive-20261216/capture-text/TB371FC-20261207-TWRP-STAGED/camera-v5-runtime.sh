#!/system/bin/sh
set -exu
HAL=/vendor/lib64/hw/camera.qcom.so
EXE=/vendor/bin/hw/android.hardware.camera.provider@2.4-service_64
SRC=/vendor/etc/tb371fc-boot-media/camera-provider
R=/dev/tb371fc-v5-camera
shaval(){ sha256sum "$1" | cut -d " " -f 1; }
test "$(getprop ro.product.vendor.device)" = TB371FC
test "$(getprop sys.boot_completed)" = 1
test "$(shaval "$HAL")" = 28e8d1ba2a7e1f769b6d315118f08ff3a12c6c7526569aeba9bbb040ed24257f
test "$(shaval "$EXE")" = 79e94b93f33a16eacd32146e6b4abd06480edd9837a2fde915e68bd17be017f5
test "$(shaval "$SRC")" = 586ddac2326110c723114ef538ce6dd47c17c27ad8bbe3a88e7ea05d2e4a7af0
test -c /dev/media0
mkdir -m 0700 "$R"
cp "$SRC" "$R/provider"
chmod 0755 "$R/provider"
chcon u:object_r:hal_camera_default_exec:s0 "$R/provider"
mounted=0
cleanup(){ set +e; if [ "$mounted" = 1 ]; then setprop ctl.stop vendor.camera-provider-2-4; nsenter -t 1 -m -- umount "$EXE"; fi; setprop ctl.start vendor.camera-provider-2-4; }
setprop ctl.stop vendor.camera-provider-2-4
trap cleanup EXIT
sleep 1
nsenter -t 1 -m -- mount --bind "$R/provider" "$EXE"
mounted=1
setprop debug.tb371fc.camera.rgb_preview 1
setprop ctl.start vendor.camera-provider-2-4
for n in 1 2 3 4 5 6 7 8 9 10; do
  cams="$(timeout 4 dumpsys media.camera | grep 'Number of camera devices:' | head -1)"
  echo "$cams"
  if [ "$cams" = "Number of camera devices: 2" ]; then trap - EXIT; echo TWO_CAMERAS_RUNTIME_VERIFIED; exit; fi
  sleep 1
done
exit 3
