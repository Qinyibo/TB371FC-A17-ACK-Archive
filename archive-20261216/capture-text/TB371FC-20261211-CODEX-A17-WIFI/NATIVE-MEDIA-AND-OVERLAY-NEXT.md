# AOSP 17 audio, Venus and overlay prerequisites

## Audio

- Prior TB371FC Android 16 source and proof are in commits 30541ca4,
  1f055fe5 and 845da25f. The PCM endpoints are MultiMedia1 playback 0
  and MultiMedia2 capture 2. The capture path uses WCD938x AMIC1 through
  SoundWire and TX_CODEC_DMA_TX_3.
- The current A17 ALSA card has playback endpoint 0 and no capture PCM.
  Check the effective firstcard module against the five-link source
  before changing audio policy. This is a kernel capture blocker.
- The A17 AIDL primary implementation has a real tinyalsa path. Its
  StreamPrimary::getCardAndDeviceId parses CARD_N_DEV_N from a port's
  address. The TB371FC primary mapping can use CARD_0_DEV_0 for playback
  and CARD_0_DEV_2 for capture once the latter exists. Preserve the
  QS routing and calibrated mixer values from the verified C sources.
- Keep Bluetooth bound to the AIDL sysbta module and USB audio bound
  to the stock AIDL USB module. Check route availability separately
  from actual speakers, recording, A2DP and USB-C listener tests.

## Venus

- Kernel source of truth is /sys/class/video4linux/video*/name. The
  current qcom-venus-decoder is video0. Do not infer its number from
  A16 documentation.
- Current IComponentStore/v4l2 is absent. The old init definition relies
  on a bind under /apex and an executable copy to /data/misc. The V4L2
  assets are already present in the physical vendor image.
- The QPR2 external/v4l2_codec2 service target is HIDL. The QPR2
  frameworks/av/media/codec2/hal/services sample has the native AIDL
  registration and minijail path but exposes an empty store. Pair
  the AIDL service entry point with the real V4L2 store and verified
  buffer-lifetime changes. Install at the vendor HAL path with its
  VINTF fragment and a private library dependency closure. Preserve
  media domain labeling and decoder node ownership by driver identity.
- A compiled probe and deterministic 60-frame AVC fixture are in
  venus-probe/. Verify advertised hardware component, 60 output
  frames, EOS, and a separate render or pixel check.

## Overlay

- overlay-physical-delta.tsv is the comparison against the physically
  flashed Wi-Fi vendor image. Match changed items by path and content.
  Keep the newer Wi-Fi AIDL files from the physical vendor.
- The physical FRP path and A17 memfd, early storage and light
  setup already have dedicated init logic. Verify they occupy their
  intended ownership and permissions before deleting autoconfig.
  Do not reintroduce its test FRP loop.
- Inventory distinguishes graphics and module payloads that need a
  native home from old zero-length service masks. Remove the actual
  obsolete physical definitions in the vendor tree. Do not copy masks.
  Leave boot-media camera diagnostics out of the media/boot acceptance
  scope. Use PRODUCT_CHARACTERISTICS := tablet and the standard window
  extensions product configuration in the device tree.
