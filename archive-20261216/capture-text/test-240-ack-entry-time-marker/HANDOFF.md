# TB371FC 240 · 入口延时校准和普通启动复验

提交 d934210ca93ff9c3bb5097f4c4557c139c2815cb，分支 exp/ack156-hardware-qualification。

ARM64 ACK primary_entry 的计时器只读标记，0 秒和 4 秒两个 Image 只差一个指令中的一个字节。基线 Image、DTB 和 ramdisk 来源都可校验，符号 CRC 保持一致。原始包、SHA256SUMS、ETW、流水及复原读回均在 D:/capture/test-240-ack-entry-time-marker/。

同一 USB 口，recovery 的 CDC 枚举由 16.099 秒变为 20.186 秒，确认该标记能产生 4.087 秒的实测位移。普通 boot_a 两次均没有 CDC 或 ADB，USBHUB3 仅在 14.991 和 14.927 秒重新枚举 Fastboot。普通路径没有相同位移。缺少正向入口证据，无法区分是否未到代码、早期计时器状态不同或独立复位计时。

238 和 239 的固件日志只能捕获当前能启动的路径，失败轮经 Fastboot 再进 recovery 后无法回读。这回两个 recovery 控制的原始 CDC 快照开头也未完整捕获，未用固件数据做时间判断。最后已从同机原 TWRP 回读恢复后的 boot_a 与 recovery_a 全区，哈希与原始备份一致。设备 A 槽原 TWRP，63%，充电中。

交叉排查目标为早于 USB 且不依赖重启留存的 ACK 实时入口证据。原机 continuous splash 的已知保留区是 0x9c000000 长度 0x02300000，扫描地址、格式和行跨度还缺同机依据。另一路是经验证的板载 UART 测试点和电平。debugfs 探针回读与纯延时阴性均不能进一步确定交接点。
