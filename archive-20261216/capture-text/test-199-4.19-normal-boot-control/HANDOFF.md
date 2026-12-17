# TB371FC 198–200 · 普通启动正对照

提交 e1df6f3a32aa418ab1b8275fa63084532fb20ce2，exp/ack156-hardware-qualification。
198 原 TWRP 完整回读成功。199 通过 boot_a 正常启动原厂 4.19 内核加 TWRP ramdisk，21.844 秒取得认证 ADB 和 199 专属标记，随后自动回 Fastboot。200 只将已验证 ACK 190 的 cmdline 改为 500 字节单字段，普通启动仍约 15 秒自动回 Fastboot，CDC 空。
设备 TB371FC-UNIT-A A 槽，3785 mV，Fastboot。boot_a 为 200，原 TWRP 与原 dtbo_a 都在，192 的 system/vendor 已留在 UFS。下一步获取 ACK 正常启动实际入口状态，避免重复试短命令行。具体文件及 SHA-256 见 evidence/android/ufs-native-198-200-normal-control.txt。