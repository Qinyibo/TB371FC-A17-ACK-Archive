# TB371FC RC6 GOLDEN BASELINE (Android 16 + Linux 6.18.65)

Frozen: 2026-12-09. This directory is the known-good rollback point for the
Android 17 (AOSP 17 QPR2) upgrade. Do not delete old backups in D:\capture.

## Trio (pulled read-only from the live device, then truncated to image length)

| file | size (B) | SHA256 |
|---|---|---|
| boot_a.img | 66,609,152 | 4bb3d5598aace68000182abb80ed90b1e14db7bb676f2d8f878656da88de2153 |
| vendor-ufs.raw | 515,756,032 | f5fb696d8aabbf0efe5c4a93ef1ef18a0b90a1e49d5233a8f62905371aecd3e4 |
| dtbo_a.img | 25,165,824 | c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372 |

Hashes above match the in-device partitions (first-N-bytes re-hash verified
2026-12-09) and the previously verified build outputs in
TB371FC-20261209-UNIFIED-RC2 / RC6 dirs. `SHA256SUMS` covers the trio.

Full-partition pulls are kept in `full/` for forensics:
- boot_a.full.img (100,663,296 B) sha256 f25cba908063ca2f2b9577d24b219ac82ff1fb37453516723cb292fbf88873b1
- vendor_a.full.raw (899,739,648 B) sha256 927dd848be00f330872b8444b1f2869c1dd79340732956c159ee1a718257080f
- dtbo_a.full.img == dtbo_a.img
- metadata.snapshot.img (16,777,216 B, read-only pull of /metadata, NEVER write back
  unless a future verified procedure says so) sha256 9e5fca05c1fe6cbdd19f28528833c096d44564eddd87cf823cbf9124299d10a9

## What RC1 -> RC6 fixed (do NOT regress these on Android 17)

1. Boot identity: kernel = PRE-RC1 golden 6.18.65 (blob CA2097B3...), boot
   header v2, os_version 11.0.0, tb371fc cmdline (pon-bootloader,
   tb371fc_usb_adb, firmware_class.path=/vendor/firmware, ttyGS0, log_buf_len)
   and the custom 13.8 KB /init + fstab.tb371fc kept byte-identical.
2. DTB: RC1 board-ufs.dtb's DP/Type-C graph (ps5169 redriver + pm8150b typec)
   made msm DRM defer forever (no renderD128 -> SurfaceFlinger EGL abort).
   RC6 DTB (920ba455..., 122,490 B) = PRE graph + grafted audio nodes
   (audio-codec wcd9380, wcd9380-rx/tx, soundwire status, dmic pinctrl+props)
   + flash led-controller under pmic@4 + rx/tx macro status=okay.
   Camera/camss/Type-C/DP/GPU graph identical to PRE.
3. Ramdisk modules: 34 new .ko stripped (30.7 MB -> 3.08 MB, vermagic kept),
   duplicates removed; vendor-overlay + tb371fc-* scripts preserved.
4. /init module chain (RC5+RC6): fault-tolerant insmod sequence with kmsg
   logging — lpass pinctrl (2) -> macro-common/rx/tx -> soundwire chain
   (soundwire-bus, slimbus, regmap-sdw, soundwire-qcom, wcd common/mbhc/
   classh, wcd938x-sdw, wcd938x) -> va-macro -> usb-audio chain
   (snd-rawmidi, snd-hwdep, snd-usbmidi-lib, snd-usb-audio) -> flash chain
   (led-class-flash, leds-qcom-flash copied into ramdisk/lib/modules/flash).
   NOTE: vendor's audio_wcd938x.ko is a 4.19 module and never loads on 6.18;
   the working codec stack is the ramdisk 6.18.65 one.
5. Vendor: EROFS rebuilt from RC1 increments (vulkan.adreno.so, vulkan
   permission xmls, media_codecs_c2.xml, tb371fc_fp_bringup.sh) with the
   three PRE fstabs restored byte-for-byte — NO formattable anywhere
   (metadata/userdata protection).
6. Flash safety: fastboot set_active a before each attempt (A-slot retry
   management), TWRP by-name dd writes only, sync + drop_caches, exact-byte
   readback hash verification, single-step rollback images kept.

## Verified state on RC6 (2026-12-09)

- boot_completed=1, surfaceflinger running, /dev/dri/card0+renderD128 present
- 114 modules loaded incl. camera stack (camss/s5k4h7/hi1339/gt9772), 41/41 sensors
- SoundWire: wcd938x codec bound on both slaves (sdw:2…00:4, sdw:3…00:3)
- Flash: /sys/class/leds/white:torch present via tb371fc_torch (pmic@5 d300)
- Fingerprint GA stack loaded (goodix_fp + qseecom_compat, TA rc=0)
- Wi-Fi up (<LAN-IP>), BT services present, battery USB 45% healthy
- Only /proc/asound/cards card is TB371FCFirstTFA (wcd938x machine route TBD)

## Rollback to this baseline (TWRP, root shell)

Push boot_a.img / vendor-ufs.raw / dtbo_a.img to /tmp, verify SHA256SUMS, then:

    umount /vendor 2>/dev/null; blockdev --setrw /dev/block/mapper/vendor_a
    dd if=/tmp/vendor-ufs.raw of=/dev/block/mapper/vendor_a bs=1048576 conv=fsync,notrunc
    dd if=/tmp/boot_a.img     of=/dev/block/by-name/boot_a   bs=1048576 conv=fsync,notrunc
    dd if=/tmp/dtbo_a.img     of=/dev/block/by-name/dtbo_a   bs=1048576 conv=fsync,notrunc
    sync; echo 3 > /proc/sys/vm/drop_caches
    head -c 515756032 /dev/block/mapper/vendor_a | sha256sum   # f5fb696d...
    head -c 66609152  /dev/block/by-name/boot_a   | sha256sum   # 4bb3d559...
    sha256sum /dev/block/by-name/dtbo_a                          # c1000d95...

NEVER write metadata or userdata partitions. Recovery into TWRP:
fastboot set_active a (if slot marked unbootable) then: fastboot reboot recovery.
