# TB371FC 233 · 无 vendor 写入的 UFS 路线

- 从原 vendor_a 直接读取 EROFS。36 KiB RAM 只读层替换 2 个 fstab 别名和 ueventd.rc。主机合并后 2792 条内容和元数据匹配 228。
- 232 的 DT fstab 挂载项被 Android 跳过。233 改首阶段 ramdisk fstab，9.098 秒成功挂载 overlay，15.798 秒成功以 loop6 为 RAM /data 并启动 F2FS 格式化。
- 233 等待 HIDL Boot Control，ADB 未枚举。约 120.25 秒回同机 Fastboot，已还原原 TWRP，recovery_a、vendor_a、boot_a、misc 摘要匹配。下轮单独核对 vendor fstab 的 /misc 路径差异，保持实体 UFS 只读。
- 镜像 D:/capture/test-233-ramdisk-fstab-overlay/test-233.img，SHA-256 636ec55371e7d036e8e129d1651e4169718ab5ae68535a4baaa3c0525046ee29。原始证据同目录下 device/ 和 stock-*.txt。
- SMB5 DeepSeek 作业 a3401c814133e66aa1101dfbe1b88300 超时。留下的补丁能独立 git apply --check，尚未合入、编译或上机。
- Git 研究分支 exp/ack156-hardware-qualification，提交 2425a695365cf8888e57989f42f06c61532ebd02。
