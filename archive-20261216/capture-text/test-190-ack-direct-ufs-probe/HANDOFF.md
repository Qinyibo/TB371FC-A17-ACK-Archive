# TB371FC 190 · 机内 UFS 直启

提交 00dbb94e7257745edbb61df92ebdea14416af038，研究分支 exp/ack156-hardware-qualification。

190 实机验证 bootloader 直接启动 ACK。六个 UFS LUN、97 个块节点。内核 4.217 秒完成现有五个 A 槽 ext4 逻辑分区的只读挂载及根目录读取，随后自动回同机 Fastboot。实机只刷 recovery_a。最终 TB371FC-UNIT-A / spinel / A / 3789 mV / 剩余重试 7，保留 190。

- 镜像 D:/capture/test-190-ack-direct-ufs-probe/test-190.img，57,110,528 字节，SHA-256 048f9155bc010e080966e371cf17567c4007044ade1dd52c03d9cd7b3f3a24ce。
- 原始证据 D:/capture/test-190-ack-direct-ufs-probe/device-r2/。
- 安装准备 D:/capture/test-186-ufs-recovery-audit/{system.img,vendor.img} 与 D:/capture/test-185-ack-ufs-data-preflight/native-boot/boot.img。188 已验证两件经 TWRP ADB 传至 tmpfs，随后板端完整 SHA-256 相符。
- 下一项是验证独立救援入口能逐件恢复目标逻辑分区，之后按授权安装镜像、初始化新数据并验收无 TF、无 USB 冷启动。原 TWRP 读回一致，ColorOS 常规启动未观察到 boot_completed。