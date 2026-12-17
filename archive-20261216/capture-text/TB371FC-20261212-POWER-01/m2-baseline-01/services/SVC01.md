## SVC01, Android feature truthfulness

This revision builds SVC01. Rebuild the previous M2V01 from 40915296f.
With the real Goodix prerequisites missing, do not advertise an Android
fingerprint sensor. SystemServer checks FEATURE_FINGERPRINT before
starting its provider. On this build vendor.fps_hal is disabled with
no startup trigger and qseecomd cannot resolve libandroidicu.so via
the legacy libxml2. Supplying a framework feature without a provider
caused a continuous retry loop. No HAL, VINTF, driver, security policy,
user data, authentication state or enrollment was changed.

Only etc/permissions/android.hardware.fingerprint.xml was omitted.
The merged manifest remained identical. Compare metadata, labels and
payload digests against M2V01. The output was 556978176 bytes, SHA-256
4fc63097190c886b99aa5bac27b5099c81ba9bfe5fe5bfd6bfdf6a1663018b5f.
Exact TWRP vendor_a readback matched. 3123 entries, 0 unlabeled.
Boot RTC01 unchanged. To restore the old declaration use M2V01.

Before, 20415 IBiometricsFingerprint requests occupied 20629 kernel
log lines covering uptime 25.734 to 34.671 s. At 258 s the same boot
still showed 96.1% CPU for hwservicemanager in a top sample.
On boot 369afc90-ddf6-4c34-8ebb-c9e791e9ff26, kernel boot_completed
action at 13.538504 s, ADB 23.75 s after recovery reboot. Early mounts
2 ms. User 0 unlocked, GPT copies and CRCs agreed, slot A successful,
Bluetooth ON, Wi-Fi IPv4 and DNS ping 2/2, thermal HAL ready, 41 sensors.
At uptime 125.51 s the kernel buffer had zero standard fingerprint
requests. PID 345 used 16 ticks at 100 Hz over 108.08 s starting at
uptime 17.43, about 0.15% of a core. The proprietary extended interface
still had two requests. Seven unrelated services still restart and
wfdhdcp retries remain. The SEPolicy VINTF warning is still present.

Fingerprint remains unavailable. Re-enable this feature only together
with a working hardware provider after real QSEE listener and key service
integration and an end-to-end enrollment and reboot test. Do not use
the absence of the framework sensor as biometric acceptance.
本地提交 ea40f36e757750429d4cc509e18a54aea3644b83
