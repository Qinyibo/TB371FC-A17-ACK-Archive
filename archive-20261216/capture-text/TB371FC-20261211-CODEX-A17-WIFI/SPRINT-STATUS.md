# TB371FC AOSP 17 QPR2 sprint, 2026-12-11

## Wi-Fi

Local atomic commit a82c45996e3b1560914b59c3ffa685e24a68ca81.
AIDL Wi-Fi and AIDL supplicant registered. Real AP count 21. Saved 5 GHz
802.11ax network associated and Android validated the network. The native
nl80211 library relink recipe reproduced a byte-identical library.
Physical vendor_a image checked with fsck.erofs and read back exactly:
f06f4f3c61c025e851fd5816414cb77965f112780fb96c8cc6547633c5a5471c.

Application networking passed after restoring Android's default restricted
networking setting from 1 to 0 and installing the original dual-ABI QPR2
WebView through PackageManager. Jelly's HTTPS navigation recorded HTTP 200.
The previous system WebView had lost its ARM32 JNI during Soong stripping.
Source fix and device evidence are in local commit `6b650ff`.

## Charging

RC12 kernel and DTBO retained. The revised boot_a replaces runtime PMIC
device creation and the observer with native device-tree nodes and the
PM8150B driver. Module loaded, registered at 0x1000 and bound.
Boot image SHA-256 re-read from the device over 66,531,328 bytes:
395a632504036b33b84c51045b99ddfa75b4bd83f3b05b7777dedeafb04dc3da.
Android completed startup and the Wi-Fi supplicant remained registered.
PC USB baseline is SDP at approximately 4.92 V, 95 mA input. The battery
reports Discharging. The separate charger yielded DCP at about 4.86 V and
95 mA input, with no net battery charge. PPS remains unverified.
No charging commit yet. DeepSeek job d69384816f4c408ce3e28cab74dbec95
timed out after 900 seconds. Codex audited the draft independently,
corrected build-time SPMI bus cells, and checked DT properties and flash.

## ALSA hardware on AOSP 17

Local hardware evidence and kernel inputs are committed as `6d40fa8`.
The running boot_a with the WCD938x capture nodes was read back over
66,650,112 bytes. SHA-256:
3518a784260fb3532c859fb7ca943e1001343971fb49906e822141ec368afb96.
The kernel-side machine and TFA9894 modules were loaded from temporary
test files. Speaker playback through C0D0 was heard at the device and all
four amplifiers reported calibration OK and unmute. C0D0 also accepted the
48 kHz stereo S16 PCM profile. WCD938x AMIC1 at C0D2 recorded the test tone
at 48 kHz with about 63 dB separation from adjacent frequencies.

The running Android policy requests 44.1 kHz playback and 8/16 kHz
capture. The 48 kHz policy candidate passes the QPR2 AIDL XML schema and
declares the two PCM addresses plus Bluetooth and USB modules. Persistent
mixer routing, app playback/record, BT A2DP and USB-C remain open.

## Venus and boot cleanup

Venus is qcom-venus-decoder on video0. video14 belongs to the camera ISP.
Native V4L2 Codec2 binder service is absent in this A17 boot. A 60-frame
AVC test fixture and a MediaCodec probe are staged locally.
The queued-buffer lifetime patch compiled against the pinned QPR2 V4L2
tree. The native AIDL Venus service also built through Soong, SHA-256
`2009b3db723a12a35adae2d328cfa7b9f82a6f5c9200d16a7fc91fd38ac44f17`.
The service has not yet been installed or passed a hardware decode.
overlay-physical-delta.tsv records the real deltas in the ramdisk vendor
layer. Removing the overlay requires migrating useful graphics and HAL
payloads, keeping physical FRP, and eliminating legacy init definitions.
Host-side label checking of the physical EROFS passed. Live Android shows
`unlabeled` on some paths supplied by the separate `/postinstall` EROFS,
including the merged `/vendor/bin/hw` and `/vendor/etc/seccomp_policy`
directories. The post-removal gate must exercise both image and runtime.
The local AOSP device product now specifies `PRODUCT_CHARACTERISTICS :=
tablet`. The existing `aosp_arm64.mk` to `gsi_release.mk` inheritance
already includes `window_extensions.mk`. The running system image still
reports `default` and awaits the system build.

DeepSeek durable read-only job `a2d952dfedc36e0d655a737fc858f01d` tracks
the native init migration audit. It timed out after 900 seconds. Codex
verified the first-stage init, native fstab and module metadata directly.
The separate QS audit `076a0dacdb1a74c177ee9c44478b411a` succeeded.

## Batch 3 transition, Dec 12 CST

Fetched and matched the full collaborator heads b8ad652c, bff9ec2d and
8cca04cc. The separate Batch 3 worktree is attached. NT36523, PS5169 and
KTZ8866 skip-unchanged patches applied to copies of the local driver
files. The KTZ Android ABI was already present at 255 with linear 11-bit
scaling, so the remaining collaborator default change is 128 to 102.
DPU 144 Hz bandwidth patch is already represented in the local source.
The vendor QSEECOM module SHA-256 starts `ed7f3b4a` and disassembles to the
heap 27/19 check and -ENODEV on a disallowed mask. The initially running
module instead matched the old ramdisk Build ID `3ed9b1ae19bd69fd747f0496d248709ce62f5c67`,
which lacked that guard. The local guarded module's Build ID is
`17e22b7901d806e2aa514cf4d7442bfe21c94841`. This is a compatible local build
of the behavior, with bytes distinct from the Batch 3 .ko blob.

`collab-batch3-inputs/boot_a_native_init_PREFLIGHT.img` uses the unchanged
current Image and DTB. It contains AOSP init plus 99 depmod-checked modules,
with no guard or vendor overlay in its ramdisk. It is 39,227,392 bytes,
SHA-256 `fef463a139905b7f5913164c3ae9381f9a8cd90ebb194f148b3870a410cdd83e`.
This first preflight is superseded by the heap-guarded staging tree and
requires the matching native vendor before flashing. The native vendor
base stage migrated the measured graphics files
and retired autoconfig and the old Bluetooth init executable and RC. The
audio APEX, Codec2 closures, final vendor label audit and reboot are pending.
