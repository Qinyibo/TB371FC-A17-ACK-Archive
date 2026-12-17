## RTC01, PM8150 RTC probe, 2026-12-13

This revision of build.sh produces RTC01. For M2B02 without RTC use
the complete b553ae336 source directory. Input Static01 and M2V01
vendor are unchanged. The resource matches arch/arm64/boot/dts/qcom/
pm8150.dtsi and 401970773 hardware/tb371fc/patches/12-board.patch.
Deleting the added node reproduces the original DTB exactly. There is
no allow-set-time, UEFI or NVMEM offset configuration. The packaged
rtc-pm8xxx.ko has build ID 9190ce68336d710901a555128e8e57beec409ad1.
The other 100 modules and firmware are byte identical. 115 modules,
6502 symbol checks, 0 errors.

Two builds and the exact 40935424-byte boot_a readback agreed on
1ca442e5c344597450a581e42537362ce02c118695496217cd79b7890cad90f5.
Boot 488ddec7-d828-4add-b3a7-4ab13e0b22c2 reached ADB in 23.89 s
from fastboot reboot. wm_boot_animation_done at uptime 13.891 s was
read back by event tag. The live message-regex waiter timed out.
User 0 unlocked, slot A marked successful, primary and backup CRCs
verified on both parent disks, 4 ms early mounts, sensor count 41,
Bluetooth ON, Wi-Fi IPv4, USB UFP, pump offline, Thermal HAL ready.

The previous missing /dev/rtc0 and repeated time_daemon exit 234
are resolved for this boot. The new rtc_device node has hctosys=1.
PID 761 was unchanged from uptime 19.95 to 122.33, and since_epoch
advanced from 3660634 to 3660736. This proves a ticking counter only.
Raw RTC date 1970-02-12, then Android used the build-date lower
bound before network time at 31.270 s. Offline UTC retention,
alarm wake and cold boot are open. No change to time services or
system policy. Seven unrelated services still restart. The on-device
VintfObject log confirms SEPolicy 30.0 fails the framework matrix.
Rollback to the previous M2B02 boot while retaining M2V01 vendor.
本地提交 10885bdb36d7fbd813a71ebadb8a6b27c30ab66f
