## Venus01, 2026-12-13

Extract the four 0017/0018/0020/0021 patches under patches/ack-61865
from 4019707736ea0c38e976afc4776bd7fda6ca2275. Supply that directory as
PATCHES. The pinned 12/7 sources already contain 0012. build-venus.sh
checks the patch files and the resulting hfi.c and vdec.c Git blob IDs
against the integrated 07-venus.patch. It builds on ext4 outside the
source tree. These two modules have the external build flag (O).
For a full source build, apply that same sequence in the kernel tree.

Only venus-core.ko and venus-dec.ko changed in the 228-entry boot archive.
Two module builds, two image builds and the exact 40935424-byte readback
matched. Boot SHA-256 a064b7f77b74c4be709573f227b17849f8c16ff8fa2eb2f9462c6aede5baf240.
The 115 deployed modules passed 6503 symbol checks. SVC03 is unchanged.
Fastboot reboot to ADB 24.109 s, wm_boot_animation_done 13.725 s,
sys.boot_completed action 13.860 s, user 0 unlocked, A successful,
early mounts 4 ms. Rollback boot is ION01 at 664414567 paired with SVC03.

Build venus-session.c with aarch64-linux-android36-clang -std=c11 -Wall
-Wextra -Werror -O2. Only run on the fixed driver after verifying the live
sysfs module build IDs against the freshly built pair. The tested IDs were
1672ec1ec6a1b7899f91448731e125aa392e2fac (core) and
14b6ae12a0f127edc2fb7d1bf6fb2d6f625a6edb (dec). On the tablet the test
obtained four DMA-BUF output slots and closed without attaching buffers
in 24/24 sessions, alternating AVC and HEVC at 1920x1080 and 3840x2160.
The decoder returned to zero users and runtime PM suspended. No HFI error
was seen in that window. Both ION01 and Venus01 have two early ICC
debugfs warnings before the module loads. Only the software C2 store
is registered. Frame decoding, crop, seek and Surface output remain untested.
