# Codec2 Offline Audit (`TB371FC` / SM8250 Venus + AIDL Codec2)

- **Audit Date**: 2026-12-06 (Offline / No device connected)
- **Pinned Source Tree**: `/var/tmp/tb371fc-codec2-patched.KVygVX`
- **Pinned Upstream Base Commit**: `eb594b7f46997c7d5f3fe8bf36011b507b0746dc`
- **Applied Patch**: `<HOST-HOME>\Downloads\codec2-tb371fc-pinned-rebuild.patch` (copy staged alongside this audit)
- **Verification on Host**:
  - `git diff` in `/var/tmp/tb371fc-codec2-patched.KVygVX` matches `codec2-tb371fc-pinned-rebuild.patch` byte-for-byte (`V4L2Decoder.cpp`, `VideoFramePool.cpp`, `VideoFramePool.h`).
  - Kernel side: ACK `6.18.65` 144 Hz build (`/var/tmp/tb371fc-sync-144-build.RAvEDW/src`) confirmed to include `0012-media-venus-vdec-fix-dmabuf-rebind-and-merge-separate-csd.patch` (`git apply --check -R` clean), and all 9 `venus-inputs/modules/*.ko` (`venus-core.ko`, `venus-dec.ko`, `v4l2-*`, `videobuf2-*`, `mc.ko`) were refreshed from `144Hz` `out/` and passed `Module.symvers` CRC audit (`missing=0, crc_mismatch=0`).
  - Firmware side: All 11 `venus.*` firmware files (`venus.mdt`, `venus.b02..b10`, `venus.b19`) are staged in `vendor-ufs-NO-CODEC2-TRANSITIONAL.raw` under `/vendor/firmware/qcom/tb371fc/` and duplicated under `venus-inputs/firmware/`.

## Why Transitional Vendor Is Labeled `NO-CODEC2-TRANSITIONAL`

- A full local host scan (`D:\capture`, `D:\TB371FC-*`, `D:\tb371fc-downloads`, `/var/tmp`) confirmed **zero** prebuilt collaborator Codec2 binaries (`android.hardware.media.c2-service-v4l2`, `libv4l2_codec2_common-hevc.so`, `libv4l2_codec2_components-fix4.so`) and **no** local AOSP 16 / LineageOS 23 `soong_ui` build tree exist on this workstation.
- Per `REQUIRE_VERIFIED_C2=1`, neither unpatched Raspberry Pi libraries nor Android 15 NDK shims may be substituted, and this offline transitional image must NOT claim hardware Codec2 userspace integration.
- When either the collaborator's verified 3 binaries OR an AOSP 16 Soong tree running `build-codec2-soong.sh` is available, `pack-ack618-ufs-cloud.sh` (`REQUIRE_VERIFIED_C2=1`) can directly overlay the 3 verified ELFs and patch `/vendor/etc/media_codecs_c2.xml` + `/vendor/etc/init/init.tb371fc.video.rc` on top of `vendor-stage1-tree`.
