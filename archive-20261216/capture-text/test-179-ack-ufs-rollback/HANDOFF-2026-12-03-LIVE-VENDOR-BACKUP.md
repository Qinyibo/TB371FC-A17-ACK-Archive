# TB371FC 无 TF 179 与机内回退

北京时间 2026-12-03，分支 exp/ack156-hardware-qualification。
179 没有刷写，沿用 177 recovery 和 178 的主机短等待。认证 ADB 219.42 秒，开机完成 241.19 秒，复现 178 的 240.91 秒。约 50 秒用于旧恢复环境及内核交接，二阶段约 140 秒完成约 2.3 GB 的 USB 暂存与校验，约 14 秒恢复 CDC、等待板级就绪，Android 交接后约 37 秒开机完成。
179 从只读 super 备出当前 vendor_a，唯一大文件 D:/capture/test-179-ack-ufs-rollback/vendor_a-v192.raw，899739648 字节，SHA-256 69d0d33d3b2fc9fe95674693f4d5f51140fcb51e0ca4072018d8e7600ad32a65。实机其余四个 A 槽逻辑摘要齐全，odm_a 匹配 R5，system_a/system_ext_a/product_a 匹配 v1.9.2 清单，待核对三份实际回退文件。单分区恢复入口待实机。设备最后为 TB371FC-UNIT-A A 槽 bootloader Fastboot，3698 mV，recovery_a 仍为 177。
证据索引见 docs/PORTING/BOOT-AND-USB-NATIVE-PLAN.md 与 docs/PORTING/UFS-NATIVE-BOOT-AUDIT.md。大备份保留本机一份。
