# M3 · 第二次关联的持续性与软件 PNO 检查

2026-12-14，同次启动 Boot20 + Vendor21，电脑 USB 供电，DPMS Off。

- [事件日志](events.log) 从 uptime 21482.16 至 22802.30 秒，共 1320.14 秒。独立实例订阅 15 个 mac80211、12 个 cfg80211 及 1 个挂起事件。只保存时间、事件类型及状态变化。8 个 CPU 的 overrun、dropped events 共 16 个计数均为 0，未出现所选事件。窗口结束后实例已移除。
- [结束快照](end.log) 关联时长 11,394 秒，即 3 小时 9 分 54 秒。beacon loss 累计仍为 1，挂起成功 0、失败 1。这个窗口没有主动扫描、主动断开或改变省电策略。首次丢信标发生在开机后 11,166.728 秒，起算点与关联时长不同，没有证据表明是固定周期。未复现不算自动重连通过。
- [现机值](live.log) 硬件 PNO 与软件 PNO 资源均为 false，wifi/software_pno_enabled 未设置。SDK 37，DeviceConfigBootstrapValues 命名空间为空，未装 system/etc/device-config-defaults。
- 用当前平板两个服务 JAR 的[实测哈希](services.sha256)与主机临时提取件逐一比对。AOSP dexdump [反汇编摘录](branches.log) 显示 isSwPnoEnabled() 实际读 0x7f02007a。在软件分支，008c 与 009a 分别检查资源和 DeviceConfig，任一为假跳到 00ab 的 [PNO is not available](wifi.dex.log)。两项都真才转入软件扫描状态。临时 JAR 已移除，未改系统文件。
- [初始化逻辑](configinfrastructure.dex.log) 与 [候选实际落位](bootstrap.log) 一致。候选 RRO 覆盖 0x7f02007a，系统默认文件中的 enabled 会转为 true。当前只证明两处输入与实机二进制吻合。旧 ABI 的 WLAN 固件标签修复不改变这两项，单刷 Vendor 也不能交付 system 内的初始化文件。没有执行设备配置写入。
- 仍需授权的匹配 system 和 Vendor 投入运行，确认实际硬件/软件/开关为 false / true / true，实测熄屏自然断开、软件 PNO、重新关联、DHCP、默认网络 VALIDATED 的顺序，测拔线后的睡眠恢复。首次信标丢失来源尚未定位，不能据此修改射频参数。
