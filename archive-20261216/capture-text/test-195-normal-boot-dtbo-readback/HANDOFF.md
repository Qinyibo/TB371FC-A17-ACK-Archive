# TB371FC 195–196 · 普通启动 DTBO 对照

提交 1e9180e9305493195eec20b3716580aa6b550c8f，exp/ack156-hardware-qualification。
同机原 dtbo_a 完整 24 MiB 备份和读回一致，且实测可从独立 Fastboot 恢复。原厂表 14 个 overlay 在两份 ACK 基础树上都报 FDT_ERR_NOTFOUND。空覆盖表逐条验证对两份树都没有改动。196 保持 190 boot_a 载荷，只换 dtbo_a，普通启动仍无串口并自动回到 Fastboot。已恢复原 dtbo_a，并从原 TWRP 读回完整 SHA-256 一致。
原始载荷与日志在本目录和 D:/capture/test-196-neutral-dtbo-normal-boot/。这个负对照不能独立确定 Lenovo ABL 的失败阶段。