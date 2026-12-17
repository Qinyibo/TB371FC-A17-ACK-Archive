# TB371FC · 原生启动 USB 总线证据及 Gemini 核对

提交 7cd06b25cc733f37680e967f567def88c5d3c37b，研究分支 exp/ack156-hardware-qualification。

同机原 TWRP → Fastboot → 原 TWRP 无刷写对照。Windows ETW 在同一物理端口收到 18d1:d00d 和 18d1:4ee7，关联同一序列号。采集脚本 tools/ack-workflow/trace-usb-boot.ps1，原始 USB 证据 D:/capture/test-238-xbl-log-control/。已再次确认原 recovery_a 完整哈希及 64% 充电状态。

同机连续开机画面留有 0x9c000000 / 0x02300000 的保留区。首帧扫描地址与格式仍缺，禁止按地址猜测写像素。216 实际普通启动参数无 skip_initramfs 或 force_normal_boot；现用 ACK 的 initramfs 解包也不受这两个字符串直接控制。

固件日志窗口在 234/236/237 的 declared RAM 之外。正准备做单窗口只读 recovery 阳性对照，是否存在 ABL 日志和能否跨复位均待验证。下次任何普通启动对照带上主机 ETW，保持既有回退。
