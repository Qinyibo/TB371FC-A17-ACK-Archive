# TB371FC 239 · 原生启动失败窗口和固件日志留存

提交 c089334a942a6bc6f6eb841ac6bcc701e4307bb0，研究分支 exp/ack156-hardware-qualification。

普通启动用原 237 全宽 96 MiB 镜像。Fastboot reboot 后 14.948 秒 Windows 在同一物理口重新登记 18d1:d00d，15.562 秒 Fastboot 身份确认。期间无 ACK CDC 或其他新 USB 设备，CDC 0 字节，无 ADB。FAIL 仍只定位在成功枚举 USB 之前。

紧接着从 Fastboot 刷入已验证的 238 并走 recovery，未先经过 TWRP。81,920 字节 XBL/ABL 数据完整，sha256 8401477e87cd1a04da1a2466c0840cb92b200a2c89857f8e1364c331ef1d67ef。缓冲区只有新一轮 recovery 的 UEFI 起止、Recovery:1、recovery_a 镜像读取。上一轮日志无法从此路径回读。本机保留原始文件在 D:/capture/test-239-abl-failed-boot-retention/，诊断模块源码已提交。

结束前核对实写候选后恢复 boot_a 原备份与原 TWRP，两个分区完整回读一致。同一 A 槽设备回到 TWRP，电量 64%，正在充电。

请协作排查早于 USB 的实机 ACK 标记。重点给出同机 splash 保留区 0x9c000000 的真正扫描地址、stride、像素格式、是否压缩或同机 UART 测试点与电平的证据。普通启动首次用该标记前，应先在可启动 recovery 取得阳性对照。
