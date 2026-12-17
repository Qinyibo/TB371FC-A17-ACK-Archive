# TB371FC 223 · 机内 misc 只读路径

2026-12-04，Asia/Shanghai。设备 TB371FC-UNIT-A，spinel，A 槽。

221 → 223 只改 DT 中 /misc 的设备路径。系统和 vendor 从 UFS 读取，metadata 和加密 userdata 仍使用 RAM 临时卷。实机在六个 UFS LUN 都只读时，成功挂载加密 F2FS /data，进入 post-fs-data，约 14 秒由保护计时器回到原机 Fastboot。实体 misc 1 MiB 前后哈希同为 8da2a417164d16dc15e3d41de1e769b8cf652c65254f784055d3c82a25c56a06。

引导镜像 D:/capture/test-223-ack-fbe-physical-misc-ro/test-223.img
SHA-256 71425f141c9dfc7ad6639af26db3dfd87e5e20aba2187715550a1cfc8e77b324。
设备在原 TWRP，原 vendor 整卷 899739648 字节已恢复并通过回读哈希 b08b1c213f00078be587f28bfeed298f2db80f1e36f463d266d28f38d25cd016。此次 ACK 试验只写 recovery_a 引导分区及临时置换经备份的 vendor_a。

提交 f2179773f6ca11b5cc9aa5ddf785b3b35b76ce25。
F2FS quota -ESRCH 尚存，222 重编启用 QFMT_V2。用户 0、持久 FBE、普通 boot_a 直启 ACK 和真实槽位写入仍待验。