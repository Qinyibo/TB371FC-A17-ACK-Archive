# TB371FC 231 · ACK 电量计实机验收

- 原 TWRP 的 CONFIG_KEXEC 关闭。走已验证 recovery_a 诊断入口，先核对同机 A 槽、备份和电压。
- 231 沿用 230 的内核、DTB 和 MM8013 模块。锁定六个 UFS LUN 与 97 个实体块节点后，五次采样稳定读到 65%、4.044 V、24.2°C，驱动路径为 /sys/bus/i2c/drivers/mm8013。
- 9.012 秒请求重启至 bootloader，主机识别同机 Fastboot。恢复原 TWRP，recovery_a 全量哈希一致。boot_a、vendor_a、misc 摘要同样匹配。设备停在原 TWRP。
- 230 完整 Android 测试仍待验。231 仅证明内核的电量计读数，SMB5 充电控制待验。
- D:/capture/test-231-ack-gauge-probe/test-231.img，SHA-256 840c33475759e31c2eb0f6242e7e0fb5df69aa11900c932e3f6b2cb00d8b6a00，原始日志在 device/。
- 研究分支 exp/ack156-hardware-qualification，提交 cd041a0398a49f03bccbb9711d3ee6d00c2e9515。
