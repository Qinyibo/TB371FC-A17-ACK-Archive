# TB371FC · 2026-12-15 · 安兔兔 12.0.4

现场为 SS03 + UG01，安兔兔及 com.antutu.benchmark.full.lite 均为 12.0.4。无线 ADB 只读采样。安兔兔结果页面经 Android UI 控件数值和四个图标对应核验，383360 CPU + 125738 GPU + 269623 MEM + 295047 UX = 1073768。未取得 RAM 动态延迟的 ns 数字。未代点提交、未重跑、未保存整屏截图。

## 时间与边界

- live.jsonl 为 21:41:29 至 21:59:14 的 214 个采样，间隔约 5 秒，随后无线 ADB 超时。live-end.txt 是重新接线后的同次启动计数器，不能把整段频率驻留比例视作无缺口的跑分数据。
- 该窗口 CPU4–7 热点最高 84.1°C，GPU 72.4°C，电池 19.6 → 21.2°C。Thermal 未提供校准外壳传感器。CPU7/GPU 上限分别为 3187200 kHz / 670000000 Hz，采样上限未下降。ram-1/2 的 15.8 秒间未增加换入换出、直接扫描及分配阻塞。
- 内核 692.750–692.799 秒记录显示 SMMU cb13 的 20 条诊断，早于安兔兔正式测试页 746.308 秒。见 display-692、mdss-* 和 antutu-fg。不可推定为 GPU、RAM 或本次视频卡顿的根因。
- 独立视频进程 17304 先后创建 3840×2160 c2.v4l2.avc.decoder 和 c2.v4l2.hevc.decoder。见 stutter-c2、stutter-metrics1 和 post-metrics。第二段 HEVC 起始 1699.967 秒，stutter-sf2 中 1701.784 到 1738.555 秒间 VRI 结果取第二列，42 个间隔中位 878.47 ms，最小 750.00 ms。仅反映应用窗口呈现。stutter-gc 统计 1642.055–1750.538 秒进程 GC 日志 909 条，含 32 条显式阻塞等待。抽样中常见 11 MiB 大对象，不能以此单独归因。输出统计每帧 12533760 B，YUV420Flexible。AOSP 本机 MediaCodec.cpp:5747 在没有 Surface 的分支后也设 isUsingOutputSurface=true。
- 下一项对照相同 4K 片源、同一解码器、同一温度和屏幕设置，分别记录 Surface、ByteBuffer 与应用逐帧处理的解码输出、呈现时间、回收和处理耗时。旧 P1V01/screen60b.log 在合成片有 3600/3600 回调，仅作历史参考。

## 无线失联与现场恢复

- 无线末样本 uptime 1758.69 秒，机主确认画面仍在动。安兔兔结果页 1879.237 秒。本地断开 1928.867 秒，1937.597 秒 ath11k MHI_CB_EE_RDDM。固件崩溃记录晚于最初失联，不能倒推首因。fw-crash-filtered.txt 保留转储哈希和筛选出的断言前缀 whal_umac_tcl_srng_suspe。未归档完整内存转储。
- 1947.109 秒 WMI_PEER_CREATE 超时，1957.349 秒 PMF QOS -108 及 ieee80211_reconfig 警告。见 wifi-crash-kernel 和 wifi-link-events。普通 Wi-Fi 开关一次仍报认证超时。已核对 PCI 17cb:1101 仅对应 wlan0，Android 关闭无线后仅重新绑定该 PCI 功能至 ath11k_pci，重新打开 Wi-Fi。2218.978 秒关联成功。信道 149，IPv4 和系统 VALIDATED 有效。ping 域名解析成功但 0/2 返回。两次 HTTP HEAD www.baidu.com 为 HTTP/1.1 200 OK，无线 TLS 与有线同一启动，原安兔兔 PID 7213 保留。见 wifi-reprobe*、wifi-validated、wifi-http、wifi-after90。
- 自检采用主机时间、设备 uptime、Android 服务和内核原始记录。仅现场恢复，无驱动持久修复、无自动重绑和 ROM 变更，无删除项。不将恢复当作长期稳定验收，更未把无响应归因到密码或路由器。
