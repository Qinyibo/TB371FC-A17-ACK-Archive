# A17 USB port HAL, M1 USB01

The stock QTI 1.2 executable could not find android.hardware.usb@1.0.so.
Replace that service and rc with a native AIDL V4 implementation, an init
service, device manifest fragment and a hal_usb_default_exec label. Keep
the configfs gadget, ADB, MTP, kernel and boot image unchanged. The shipped
kernel advertises only sink and device, both read-only. Unsupported controls
report NOT_SUPPORTED. Observe roles and the USB controller through sysfs
and use kernel uevents for updates.

## Rebuild

Use LF files, the A17 QPR2 tree with its host tools on PATH, NDK clang bin
directory as recorded in /var/tmp/tb371fc-front-ndk-path, a read-only mount
of vendor-bootctl.img at VENDOR, and absolute paths to fresh scratch dirs.
The pinned M1 repack requires root on WSL ext4 for mounts and xattrs.

    bash build-usb.sh "$AOSP" "$NDK_BIN" "$VENDOR" "$SCRATCH/build"
    bash pack-usb.sh "$INPUT" "$SCRATCH/build/android.hardware.usb-service.tb371fc" \
        "$REPO/aosp17/kernel/audio/m1/audit-labels.py" "$SCRATCH/pack"

Android.bp describes the permanent device module. This test used the
frozen AIDL sources and the NDK build script. Full product integration and
an independent clean-room build are still pending.

| Image | Bytes | SHA-256 |
|---|---:|---|
| vendor-bootctl.img | 555274240 | 735cfc248d6a6b80068319d32c23c94845825324cbdad0777e7aa03a18c9917c |
| vendor-usb01.img | 556662784 | 4cb83a37125a94c56c31a08ca86378552d1b35e3e9262b6fd4684a76dcbfa573 |
| boot-a17-early-ufs.img, retained | 61390848 | affce3b2d7063894cc3ff308b6ca6ca4ba95f91689781ef57e2de179245cede9 |

## Device acceptance, 2026-12-13

M1 USB01, Android boot 0898f68d-3443-496d-a160-a4054b4a1495.
TWRP 3.7.1, A slot, 25%, 3717 mV. Exact readback matched the
output above. 3213 objects, zero unlabeled. ADB watcher 26.187 s.
At uptime 103.57 s, boot_completed 1, user 0 RUNNING_UNLOCKED, bootctl
success 1, early mount_all 7 ms, 41 sensors, BT on, Wi-Fi enabled,
PCM 00-00 and 00-02 present. The new executable links to vendor libcutils.
The old HIDL service and rc are absent. Restarting snapshot 24 to 23.

    android.hardware.usb.IUsb/default
    u:r:hal_usb_default:s0 system pid 1236
    is_simulation_active=false
    id=port0 connected=true current_mode=ufp power_role=sink data_role=device
    usb_data_status=enabled usb_hal_version=20
    sysfs: reverse / default / configured

The framework reports USB_HAL_V2_0 for this AIDL transport. The AIDL
interface version is 4. Observed a permissive AVC for directory search
from hal_usb_default to vendor_sysfs_usb_c. Resolve with a bounded policy
and proper sysfs labels before enforcing. Cable reversal, disconnection
notification and reconnection require separate physical evidence. OTG,
DP, USB audio and high-speed throughput are outside this check.

Local evidence under TB371FC-20261212-POWER-01/m1-svc-audit includes
pack-usb01.log, usb01-live and usb01-verified. No user payload is needed.
