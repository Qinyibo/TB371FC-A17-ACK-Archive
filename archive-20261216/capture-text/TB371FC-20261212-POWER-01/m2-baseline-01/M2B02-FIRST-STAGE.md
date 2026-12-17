# M2B02 native first stage for the physical M2V01 vendor

Rebuild as root on ext4, in an unused directory, with Debian bootimg tools,
kmod, GNU cpio and gzip. The build does not flash anything.

    bash build.sh /path/to/boot-static01.img /absolute/new/workdir
    python3 verify.py /path/to/adb

This is a deterministic migration from a pinned input, not yet a clean AOSP
source build. Static01 supplies the original AOSP ELF init, kernel, DTB,
firmware and modules. The build checks header v2 replay, module order,
ramdisk contents and partition fit. modules.list defines the load order
explicitly, including the three V4L2 dependency providers. No shell runs
as PID 1. Only the four real first-stage fstab entries are present.
The new archive excludes the recovery-style shell tools, forced read-only
loop, timer, synthetic partition files, overlay module, secondary vendor
image, loop mapping, and diagnostic USB startup.

For this particular 128 GB unit the six physical layout checks moved to
the host. Run verify.py on the booted device before changing the baseline
and after boot. It also checks slot success, FRP resolution, user 0,
early mount time and PID 1 mount sources. It does not authorize flashing.
The vendor must already be M2V01 (see ../physical). Roll back boot first
to Static01 with M2V01 still installed. Their pairing was tested before
this transition. Do not restore Thermal01 under the new boot.

## Hardware evidence, 2026-12-13

* boot.img 40935424 bytes, SHA-256
  e438ab5dc15cfca0673972ca1eab6937b01b5b6629df6c6dddd981d317bc2fc8
  matched boot_a readback and an independent fresh rebuild.
* Vendor SHA-256
  5b88776fee1ac6342afa254ca958f68a3e1fb4aad21fba25acd292777bec225d.
  Module ABI audit across 100 first stage + 14 vendor modules found
  zero errors in 6471 checks.
* Boots f29b8ea7-f157-487d-89fa-f27573357003 and
  a06619d9-def3-46f4-9342-18e8bb9128cd. init loaded 100 modules
  in 1833 / 1779 ms. Early mount_all 5 / 2 ms. Both boots reached
  RUNNING_UNLOCKED. First boot observed through uptime 467.38 s.
  Second boot from bootloader reboot to ADB 23.64 s on host, kernel
  uptime 9.21 s at ADB, sys.boot_completed=1 action at 14.206179 s.
* One ro EROFS vendor_a mount. Single ro mounts for persist, modem,
  DSP and Bluetooth. The previous 92 of 97 UFS nodes flagged ro are
  down to sde4, sde5 and sde9, the three read-only firmware partitions.
  No writable override. Slot A successful, retries 6 in bootloader.
  Both subsequent GPT audits agree on primary and backup, valid CRCs
  for sdb and sde, boot_a attribute 0x77. Boot control was automatic.
* Both boots had Wi-Fi IPv4 and 2/2 DNS-name pings, Bluetooth ON,
  41 sensors, thermal HAL ready, USB device mode, eight power labels
  and AOSP cpustatsd running. No acoustic or external supply test.
* Still permissive. Eight legacy restart loops remain. Launcher is
  behind an Android system warning. Host VINTF comparison rejects
  vendor SEPolicy 30.0 against the framework matrix. No policy
  override. Cold power-on and full system acceptance remain open.
本地提交 b553ae336337cd9c12c775703a7ab61fa36e43ef
