set -eu
id -u
getprop ro.twrp.version
getprop ro.boot.serialno
getprop ro.boot.slot_suffix
cat /proc/sys/kernel/random/boot_id /proc/uptime
printf '\n=== display connector ===\n'
for item in status enabled dpms modes; do cat "/sys/class/drm/card0-DSI-1/$item" 2>/dev/null || true; done
printf '\n=== active display interrupts T0 ===\n'
grep -iE 'mdss|sde|dsi|dpu' /proc/interrupts || true
sleep 2
printf '\n=== active display interrupts T2 ===\n'
grep -iE 'mdss|sde|dsi|dpu' /proc/interrupts || true
printf '\n=== boot splash and reserved memory ===\n'
dmesg | grep -iE 'cont_splash|disp_rdump_region' | grep -vE 'command line|Kernel command' || true
printf '\n=== physical memory boundary ===\n'
grep -iE '9c000000|9e300000|splash' /proc/iomem || true
printf '\n=== debugfs ===\n'
grep debugfs /proc/filesystems || true
printf '\n=== selected partition integrity ===\n'
sha256sum /dev/block/bootdevice/by-name/boot_a /dev/block/bootdevice/by-name/recovery_a
