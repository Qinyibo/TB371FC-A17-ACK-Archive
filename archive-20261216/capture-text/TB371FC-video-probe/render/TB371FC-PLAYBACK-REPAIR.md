# TB371FC: native AVC playback / Mesa multi-plane import

- Last verified rollback image (v7): boot hash 437836b96e302ae86f4f6a41c3505ff31ecbe2794e4b8a8e98ea3d32f9d59b1d. Includes working early FUSE mount and camera encoding.
- Candidate v8 boot hash: 0e7ec4993e12c4f733f82b70123b22421b22815f057f65d2fe7affb8ecd85d8d. Only added the arm64 libEGL_mesa.so vendor overlay override; kernel/DTB/boot slot layout, FUSE, and media service payloads unchanged.
- Candidate EGL hash: 4e4c52958971725c93a6176a217a3b2d34efa2c2a5b49568f3cf3d7c859c3447.
- Observed predecessor: SurfaceFlinger aborts in Ganesh texture creation on HAL YV12 (0x32315659). An isolated AHardwareBuffer/EGLImage test reproduced import failure with synthetic buffers, without starting SurfaceFlinger or reading any camera media.
- Fix: Mesa AOSPless Android path reads the existing minigbm planar handle only after checking magic, layout, planes, format, sizes, fd count, strides, and linear modifier. Translate minigbm YVU420_ANDROID (0x37393939) to external DRM YVU420 (0x32315659), retain actual luma/chroma strides/offsets, preserve original path for other formats. The complete local source delta is mesa-minigbm-yuv.patch.
- Isolated device verification confirmed explicit NV12/YV12 EGLImage import and RGB regression checks, without replacing the system EGL library in its mount namespace.
- A first cold-boot candidate trial preserved FUSE/storage and QS, encoded two 40-frame camera streams, and actually presented test frames; the verifier falsely reported 0 because SurfaceFlinger list output wrapped names in RequestedLayerState. The rollback returned to v7. The second verifier uses canonical layer names and cumulative SurfaceFlinger time stats for each unique gallery playback.
- No front sensor or image tuning changes included. Existing unverified front candidate is HI1339.

## Camera launch regression
- On v9, PackageManager advertised android.hardware.camera.front, sourced from the stock vendor camera configuration. Camera HAL listed only one rear camera. CameraX repeatedly waited for a nonexistent front ID; a mode click before the session was bound could throw Camera configuration is null. A normal launcher opening eventually emitted real rear preview frames, proving this is not a missing back camera.
- v10 only adds a vendor SystemConfig unavailable-feature record for the unimplemented front capability. Remove that mask only after registering and validating a real front camera.
- v9 remains the guarded rollback; v10 has unchanged APK, camera driver, storage configuration, media codec settings, and playback fixes.
