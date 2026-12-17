#!/system/bin/sh
set -eu
flag=/data/local/tmp/tb371fc-r2-usb-hold.enabled
state=/sys/class/udc/a600000.usb/state
cfg=/config/usb_gadget/tb371fc-diag/configs
jar=/data/local/tmp/tb371fc-r2-usb-hold.jar
live=
cleanup() { if [ -n "$live" ]; then kill "$live" 2>/dev/null || true; fi; }
trap cleanup EXIT HUP INT TERM
while [ -f "$flag" ]; do
  if [ "$(cat "$state" 2>/dev/null)" = configured ] && [ "$(getprop init.svc.adbd)" = running ] &&
     find "$cfg" -maxdepth 2 -type l -exec ls -l {} \; 2>/dev/null | grep -q '/ffs.adb /data/local/tmp/tb371fc-r2-usb-hold.enabled; chmod 600 /data/local/tmp/tb371fc-r2-usb-hold.enabled; (nohup sh /data/local/tmp/tb371fc-r2-usb-hold-guardian.sh > /data/local/tmp/tb371fc-r2-usb-hold.log 2>&1 </dev/null & echo $!)')
for i in range(8):
 time.sleep(1)
 log=sh('cat /data/local/tmp/tb371fc-r2-usb-hold.log')
 if 'HOLD_ACQUIRED' in log and 'TB371FC:R2-usb-adb' in sh('dumpsys power | grep -F "TB371FC:R2-usb-adb"'):
  print('HOT_HOLD_VERIFIED',digest,log,flush=True);break
else:
 sh('rm -f /data/local/tmp/tb371fc-r2-usb-hold.enabled')
 raise RuntimeError('hot hold was not verified; screen unchanged: '+log)
; then
    if [ -z "$live" ] || ! kill -0 "$live" 2>/dev/null; then
      CLASSPATH="$jar" app_process /system/bin Tb371UsbHold &
      live=$!
    fi
  else
    cleanup
    live=
  fi
  if [ -n "$live" ]; then sleep 1; else sleep 4; fi
done
