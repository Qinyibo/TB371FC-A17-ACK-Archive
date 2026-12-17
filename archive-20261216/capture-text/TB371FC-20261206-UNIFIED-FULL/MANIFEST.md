# TB371FC-20261206-UNIFIED-FULL Artifact Manifest

Generated: 2026-12-06 CST  
Kernel: `Linux 6.18.65-tb371fc-android16-firststage` (`/var/tmp/tb371fc-sync-full-build/out/arch/arm64/boot/Image.gz`)  
Module Audit: `MODULE_AUDIT checked=97 bad_ver=0 missing=0 crc_mismatch=0`  
ABI Diff vs 144Hz Baseline (`/var/tmp/tb371fc-sync-full-build/ABI-AGAINST-144.diff`): `0` lines

## Dual Native Cold-Boot Fixes Implemented
1. **RAM-Backed Writable `hexagonrpcd` on `/dev/sns_reg_rw` (Eliminates ~63s SLPI Cold-Boot Stall)**:
   - **Root Cause**: `hexagonrpcd` (`apps_std.c`) rejected `'w'`/`'a'` in `apps_std_fopen_with_env` with `AEE_EUNSUPPORTED`, causing SLPI (`sns_registry_osa.c`) to retry writing `/mnt/vendor/persist/sensors/registry/registry/../temp.json` 10× with 20ms sleeps across ~283 registry groups (`2,830` failures, ~58–63s total stall) and `listener.c` capped RPC `inbufs` at `256` B.
   - **Fix**:
     - `0002-hexagonrpcd-support-fast-rw-persist-registry.patch` implements writable `apps_std_fopen`, `apps_std_fopen_with_env`, `apps_std_fwrite` (`msg_id=5`), `apps_std_fremove` (`msg_id=24`), `apps_std_mkdir` (`msg_id=29`), `apps_std_rmdir` (`msg_id=30`), `apps_std_ftrunc` (`msg_id=32`), and `apps_std_frename` (`msg_id=33`) (matching stock `libsdsprpc.so`), expands `listener.c` `inbufs` to `65536` B, handles `0`-byte sequences in `iobuffer.c`, and keeps virtual/sysfs directories strictly read-only.
     - `init.tb371fc.adsp.rc` copies `/mnt/vendor/persist/sensors/registry/.` into RAM `tmpfs` `/dev/sns_reg_rw/` at `on fs` while keeping physical `sda2` (`persist`) mounted `ro`.
     - `mkfs.erofs -T 1230768000` aligns `/vendor/etc/sensors/config/*.json` timestamps (`VENDOR_CFG_MTIME=1230768000`), and `tb371fc-sensors-coldboot.sh` / 72s soft-reboot hack is completely removed.
2. **`adsp`/`slpi` Pre-Handoff Ready Sync (Fixes `adsp.b11` `-ENOENT` Race)**:
   - `ramdisk-tree/init` polls `remoteproc` up to 2.5s (`usleep 100000`) right after `insmod qcom_q6v5_pas.ko` until both `adsp` and `slpi` report `running` (`TB371FC_RPROC_READY adsp=running slpi=running ticks=2`) before `exec /bin/tb371fc-android-guard handoff`.

## Verified Live Cold-Boot Benchmarks (`verify-native-fast-coldboot.txt`)
- **First Native Boot Ready (`sys.boot_completed=1`, NO 72s wait, NO framework soft-reboot)**: `46s` uptime (`ro.boottime.vendor.tb371fc_hexagonrpcd_sdsp=5.811s`, `ro.boottime.vendor.sensors-hal-2-0-multihal=14.858s`)
- **`StartNativeSensorService`**: **`10ms`** (vs `17,489ms–19,605ms` timeout failure before)
- **`hexagonrpcd` Writes**: `syscw=337`, `wchar=78150` (`0` failed `temp.json` retries; `sns_reg_rw_count=334`), `/mnt/vendor/persist` confirmed `ro`
- **All Subsystems**: `Total 41 h/w sensors, 41 running 0 disabled`, `bu52053nvx Hall Effect Sensor Wakeup (connections=1)` + `TB371FC Hall Lid Switch` (`SW_LID`), live `bmi3x0 Accelerometer` events, `remoteproc0: slpi running` + `remoteproc1: adsp running`, `AUDIO_RESULT=0` (`TB371FCFirstTFA`), `CAMERA_RESULT=0` (`Number of camera devices: 1`), `DEADLINE_RELEASED_HARDWARE_WATCHDOG_ACTIVE`, `IComponentStore/v4l2: found` (`c2.v4l2.avc.decoder`, `c2.v4l2.hevc.decoder`), `btlinux` `state: ON` (`Bluetooth crashed 0 times`), `144.00 Hz` display, touch + AP500U pen + POGO keyboard/touchpad, `wlan0 UP`, `cpufreq` 3 clusters + `cpuidle` `psci_idle`, single `pd-mapper`, `0` crashing services.

## Integrated Components
- **Display & Touch (144Hz + Stylus)**: `0010`–`0013` kernel baseline, `panel-novatek-nt36523.ko`, `tb371fc-ktz8866.ko`, OOT rebuilt `nt36523_ts.ko`
- **Camera**: OOT rebuilt `s5k4h7.ko`, `camcc-sm8250.ko`, `i2c-qcom-cci.ko`, `qcom-camss.ko`, V4L2/VB2 stack + `vendor/etc/tb371fc-boot-media/`
- **Video Decode (Venus AIDL V4L2 Codec2)**: `venus-core.ko`, `venus-dec.ko`, `v4l2-mem2mem.ko`, `videobuf2-dma-contig.ko`, `/vendor/firmware/qcom/tb371fc/venus.*`, `/vendor/tb371fc-c2-v4l2/` (HEVC `libv4l2_codec2_common-hevc.so` + `libv4l2_codec2_components-fix4.so`, `libstagefright_foundation.so` removed), `android.hardware.media.c2-v4l2.xml`, `media_codecs_c2.xml`, `init.tb371fc.video.rc`
- **4x TFA9894 QS Audio (`TB371FCFirstTFA`)**: `q6afe-dai.c` (`qcom,tdm-data-out`), DTB `dai@18` + `service@7/dais/dai@0` (`direction=2`) + `i2c@884000/tfa98xx@34..37`, OOT rebuilt `snd-soc-tfa98xx.ko` + `tb371fc_firstcard_listen.ko`, `tfa98xx_QS.cnt` (`a3f64160...`), 32-bit `audio.primary.kona.so`, `init.tb371fc.audio.rc`
- **Sensors + Magnetic Hall Lid (`41 sensors` + `SW_LID`)**: `CONFIG_INPUT_UINPUT=y`, `fastrpc.ko` + `qcom_q6v5_pas.ko` + ADSP/SLPI firmware + `*.jsn`, `hexagonrpcd-rw-fixed` + `/dev/sns_reg_rw` tmpfs registry, `tb371fc-hall-lid`, `init.tb371fc.adsp.rc` (no soft-reboot script), disabled `sensors-hal-2-0-multihal.rc`
- **QCA6390 Bluetooth (`hci0` + `btlinux` AIDL HAL)**: `0009-bluetooth-allow-af-bluetooth-in-non-init-netns.patch`, builtin `qca/htbtfw20.tlv` + `qca/htnv20.bin`, `hci_uart.ko` stack, DTB `vreg_l16a` (`ldo16`), `bt-en-default-state` (`gpio21`), `qca6390-pmu/regulators/ldo4`, `serial@998000/bluetooth` (`qcom,qca6390-bt`, `swctrl-gpios = gpio124`), `android.hardware.bluetooth-service.btlinux`, cleaned `etc/vintf/manifest.xml`
- **Power / PMIC / Crashing Services Cleanup**: stripped `cpuidle.off=1 cpufreq.off=1` from `boot_a` cmdline (kept `firmware_class.path=/vendor/firmware`), removed/masked crashing services, updated `start.sh` and `tb371fc-autoconfig.sh`.

## Files & SHA-256 (`SHA256SUMS`)
- `boot_a-unified-full.img`: `594451a64eea6dfcdd81d6eceebb55ff752dd98243460ea4f789ba1a6b5eaa04` (raw payload `53,723,136` B / `51.23 MiB`, padded `100,663,296` B)
- `vendor-ufs-UNIFIED-FULL.raw`: `2b9924bc6fe0c085f064a5406c8904fb92c0012395daedbdf486b7037c1f3391` (`521,252,864` B / `498M` EROFS lz4hc, `fsck.erofs` readback verified)
- `unified-board-full.dtb`: `bbc2bc8c09bb4e754551fc72edfc4212be2b566f028ff8c980ba2182184d85b8` (`120,337` B, `fdtoverlay` verified)
- `dtbo_a.img`: `c1000d95b0177df0f52b93a941352b42a6aaf6c8c64c2b4653778ac26cedd372` (`25,165,824` B)
- `ordinary-boot.dtbo`: `880b3222322365e0c339fc17257bce36238bc94b454fd7` (`395` B)
- `hexagonrpcd-rw-fixed`: `d7ec8047317b2b548189ac6fcb2ce8676428af48d0b3edcf64d383ba4a6b2242` (`664,680` B, static ARM64)
- `0002-hexagonrpcd-support-fast-rw-persist-registry.patch`: `33,982` B
- `biometrics-modules/`: matching `tb371fc_goodix_fp.ko`, `tb371fc_goodix_wiring_diag.ko`, `tb371fc_qseecom_probe.ko` (checked in `MODULE_AUDIT`)
