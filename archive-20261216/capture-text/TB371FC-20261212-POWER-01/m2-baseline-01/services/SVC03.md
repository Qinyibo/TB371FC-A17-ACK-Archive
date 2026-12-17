## SVC03, AOSP vendor Binder manager and per-process library selection

Rebuild the previous SVC02 from f0f976cde. In the A17 QPR2 build tree
with the generated tb371fc graph, frameworks/native revision
593e3052380a5890d9c5fcefcda1e7275f6a2c01, run

    prebuilts/build-tools/linux-x86/bin/ninja -j4 -f out/combined-tb371fc.ninja \
        out/target/product/tb371fc/vendor/bin/vndservicemanager \
        out/target/product/tb371fc/vendor/bin/vndservice

Only the first binary is installed. Source remained unchanged. The
previous manager imported BpBinder::handle(), absent from both sets
of libraries. Its 103184-byte replacement hash is checked at packaging.
Keep the product's core service scope. Use ServiceCapacityLow and the
kmsg descriptor, without adding group restart actions. Both this manager
and the existing capability store now use the existing a17-hals directory
in their own processes. The default XML library depended on unavailable
libandroidicu. No global library change. All other files, module bytes,
file modes, owners, labels and merged VINTF declarations were preserved.

Two clean packs and exact TWRP readback matched 555429888 bytes,
SHA-256 86f1ade28bd4784348a87ee731b2a9ddb9a63527c396226954e7400c8bc78944,
3113 entries, zero unlabeled. Boot 2c8d99a3-e916-4850-b45e-f058f29243ae
on RTC01. Recovery reboot to ADB 24.015 s, early mounts 3 ms,
boot_completed at uptime 13.762672 s. User 0 unlocked. GPT copies and
CRCs agreed on both parent disks. Slot A marked successful. Bluetooth ON,
41 sensors, thermal HAL ready, Wi-Fi IPv4 and DNS ping 2/2.

PID 337 on /dev/vndbinder used a17-hals/libbinder.so and owned node 1.
The AOSP vndservice probe in tmpfs with the same library path reported
manager: [android.os.IServiceManager]. The old vendor CLI still fails on
Parcel::print. Do not use its failure as a manager test. PID 618 mapped
a17-hals/libxml2.so and lshal reported ICapabilityConfigStore/default.
Both services remained in their original processes through 76 s.

Enforcing is not validated. Permissive AVCs include manager kmsg write
and capability store debug property read. Camera and Widevine still
restart. Restoring SVC02 reverts these three changes.
本地提交 c052cbb6b8574ac65529895b8dd3bd47b4719e68
