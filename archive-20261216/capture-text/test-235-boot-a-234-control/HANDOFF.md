# TB371FC 234–235 · Boot Control 通过，普通启动未通过

- 234 仅在 36 KiB RAM vendor 叠加层纠正 /misc 的路径为 /dev/block/by-name/misc。内核 24.375 秒 init_user0 成功，32.50 秒完成 RAM PDB fixture 探针，48.46 秒确认 sys.boot_completed=1。机内 UFS 提供 Android system/vendor，测试 /data 仍在 RAM。原 TWRP 恢复通过，vendor 未刷写。
- 235 使用同一份 234 载荷，尾部补零至 96 MiB，只通过 boot_a 普通启动。约 15.44 秒回 Fastboot，CDC 0 字节，无 ADB。原 boot_a 与原 TWRP 已读回核对，vendor_a 和 misc 同样匹配。最后留在原 TWRP。
- 仍需取得 boot_a 普通启动的直接早期证据，并验证机内持久 FBE。
- SMB5 草稿补齐来自上游/Qualcomm 的两个定义后，相关 ARM64 对象编译通过，尚未构建完整内核或上机。日志和补丁在 D:/capture/test-234-vendor-native-misc/。
- Git 研究分支 exp/ack156-hardware-qualification，提交 cf1bc8c8a219a0e5d33ce3187f5f69a0ef8eaaae。
