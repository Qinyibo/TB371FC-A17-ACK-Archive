## ION01, 2026-12-13

RTC01 loaded the module from boot (3ed9b1ae19bd69fd747f0496d248709ce62f5c67).
The physical vendor copy already had the heap filter but was never selected.
Use the repository source matching the 27/19 guard from 063c1cb and b8ad652c.
The filter requires a mask containing at least one of these bits. The new
module's .text matches the SVC03 copy, SHA-256
91c62cd19d63b2fc3d852d4b1d657fd30473740086a8175de9906e26588997cf.
No change to kernel, DTB, options, load order, firmware or other 100 modules.

Two independent packs and the exact 40935424-byte boot_a readback matched
f6cedb8b3e2318d9cdccf7fbbb1528a0c65948eccef68a1e3fc0efafe5fc2493.
The deployed kernel and SVC03 vendor module set passed 6502 CRC checks.
First stage loaded the driver at 3.696 s. The running module's sysfs
.note.gnu.build-id payload was 301ca2fd5cd90b3358d332f903f7bf9d07f6987f.
On this build only, the standalone root probe compiled with NDK r30 passed.

    aarch64-linux-android36-clang -std=c11 -D_GNU_SOURCE -Wall -Wextra -Werror -O2 \
        -I"$ANDROID_BUILD_TOP/system/memory/libion/kernel-headers" heap-check.c -o heap-check
    generic ION heaps=0, system ION=ENODEV, dma_heap/system=4096 OK

The probe never requests secure heaps. Neither secure clients nor video
decoding are covered. /dev/ion still has the generic device label and
access denials in permissive mode. Track policy separately before enforcing.

Host reboot to ADB 23.672 s, wm_boot_animation_done at uptime 13.485 s,
mount_all.early 4 ms, user 0 unlocked, A marked successful, sdb and sde
primary and backup GPT CRCs valid. This is a warm reboot. SVC03 stays
unchanged. Rollback is the RTC01 boot built at 10885bdb3 with SVC03.
