# TB371FC UFS 回退文件完整性

北京时间 2026-12-03，分支 exp/ack156-hardware-qualification。上一份无 TF 实机基线为 177。
主机逐件验证 D:/TB371FC-release/R108-R5-reflash-20261122/super-parts-32m 的 385 个 sparse 分片，长度及 SHA-256 均与清单一致，偏移连续覆盖 12,884,901,888 字节。清单 SHA-256 b001fadc5a65dccecf64404c9814280f27b556012450bedb1f4735c8465ab46c，日志文件 D:/capture/test-177-ack-dsi-150s/ufs-rollback-chunks.json。
同机 bootloader Fastboot 返回 is-userspace=no，查询 system_a、vendor_a 的 is-logical 和大小返回变量不存在。R5 归档本机完整性已验。后续需要实测独立 fastbootd 或其他按单分区恢复的入口，并核对当前逻辑分区全内容。
本轮无写入机内分区的操作。设备仍处于已验证的 A 槽 Fastboot，recovery_a 仍为 177。证据见 docs/PORTING/UFS-NATIVE-BOOT-AUDIT.md。
