# Batch 3 to AOSP 17 native vendor

Base: b8ad652cc34fa69c8871e4264a6b0cfdd0085760. The four driver
patches staged in the Batch 3 worktree are byte-identical to their Git
objects at 8cca04ccbd1e744649f9cdc8969cd9fab46668af. Their kernel
applicability was checked separately against the extracted 6.18.65
build tree. Do not treat an extracted build tree as a new Batch 3 build.

## Native inputs and permissions

- Preserve A17 RC19h `libwifi-hal-emu`, `wpa_supplicant`, the Rust lights HAL
  and the effective `vendor.tb371fc-bluetooth` service. The overlay's
  `android.hardware.bluetooth-service.btlinux.rc` adds `oem_2901` to the
  obsolete second BT daemon. Remove the physical second definition and its
  executable/declaration only after confirming that they have no consumers.
- The physical `init.target.rc` already has the correct `soc@0` UFS path.
  Preserve that path, set the real `a600000.usb` UDC in source, and remove
  stale downstream audio module loads. Resolve USB property writers from
  the actual Android init graph before removing the old helper.
- Keep the physical metadata and encrypted userdata fstab lines identical.
  Preserve actual FRP identity and permissions through device configuration.
  Move only needed read-only mounts to the physical vendor fstab. The overlay
  ADSP RC attempted a writable persist mount before its read-only mount. Use
  only the read-only mount and the collaborator's sensor registry support.
- `/system` and `/vendor` stay on the physical logical UFS partitions. The
  current guard marked most block nodes read-only before execing the same
  AOSP init shipped in the build. Native first-stage init can use
  `/lib/modules/<uname -r>/modules.load` and dependencies. Audit resulting
  fstab actions and the real `misc` handling before removing that guard.
  Do not recreate the scratch misc loop.

## Explicit vendor changes

- Preserve required 32-bit EGL/GLES and Gallium files in their current
  Mesa loader paths. Keep the scoped `libgallium_dri.so` symlink where a
  real consumer needs it. Keep the validated 64-bit Mesa resources.
- Both current `vulkan.freedreno.so` symlinks resolve through a file named
  `vulkan.adreno.so`. Confirm the target exports Mesa Turnip, retain the
  module under `vulkan.freedreno.so`, and remove the legacy alias and
  actual proprietary implementation. Remove the legacy 32-bit OMX and
  QTI C2 declarations when their replacements are ready.
- Install the source-built audio APEX in place of the old APEX, the
  schema-validated audio policies, the mixer XML and the USB AIDL fragment.
  Load the QS modules through standard module metadata with verified
  calibration firmware and parameters before AudioFlinger opens the PCM.
- Install the QPR2-built V4L2 AIDL Codec2 service and use its resolved vendor
  dependencies. Retire `init.tb371fc.video.rc`, the vendor old V4L2 fragment,
  the service copy to `/data/misc`, and the APEX bind mount together. The
  device's Venus decoder is video0. video14 is the camera ISP.
- Remove `tb371fc-autoconfig.rc` with its script and retire the outdated
  empty masking RC files along with the physical obsolete service definitions.
  Leave camera work out of this candidate. Do not copy the postinstall layer.

## Checks before writing vendor_a

Keep the actual root A17 ABI and policy, check dependency closure and native
file labels, run fsck.erofs, and enforce 580,661,248 bytes. TWRP transfer
must verify byte-for-byte readback. Once native boot is packaged and
verified, check cold boot, mounts, display, Wi-Fi application, AudioFlinger,
Venus decode, Bluetooth, sensors and FRP on the device.
