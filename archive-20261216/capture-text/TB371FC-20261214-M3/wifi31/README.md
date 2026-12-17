# Wi-Fi 31 · 熄屏失联与自动重连

[日志摘录](first-loss.log)按 Android 单调时间排列，已隐去网络标识。与 [Power30](../power30/README.md) 同一 boot ID。Android 挂起统计保持 0 成功、1 失败，屏幕熄灭，供电来自电脑 USB。不能归因于进入深睡，也不能据此断言 AP 或固件损坏。

- 11166.728 秒报告 BEACON-LOSS，11166.885 秒本地断开，reason=4。断开时报告 −33 dBm、5745 MHz。仅凭信号强度无法排除接入点瞬断或射频原因。
- 11166.935 至 11176.986 秒，WifiScanningService 一共 6 次报告 PNO is not available。框架给出 Failed to successfully start PNO scan for 5 times。按一次初始请求与五次重新调度记录。
- 约 251 秒后仍未恢复。主机只执行了一次 cmd wifi start-scan。命令返回后测得 11417.75 秒，11418.919 秒收到 21 个结果，11419.030 秒完成关联，11419.150 秒收到 DHCP ACK。后续 ping 3/3 和 HTTP HEAD 200。[501 秒后的关联状态](recovered.log) 仍为 up，省电开启，beacon loss 计数 1。此操作未写网络配置，不能算自动重连通过。
- 这与 12 月 13 日 C208 的熄屏切换记录独立复现了同一 PNO 报错。首次信标丢失和无自动扫描应分别验证。ath11k 源码存在 WMI_ROAM_REASON_BEACON_MISS 及 ieee80211_beacon_loss 路径，当前无事件来源的直接证据，未擅自调整缺省省电策略。

## 原生候选

[补丁](pno.patch) 整合此前保存在 D:/capture/TB371FC-20261212-POWER-01/m6-config/pno 的 A17 方案，已用最新工作树检查应用。仅把 AOSP 自带软件 PNO 的两个开关放入配套产品。未更改上游 Wi-Fi 源码、周期或网络凭据，不加循环扫描脚本。

- 内核 ath11k 的 16 个匹配槽用于 WoW net detect。该版无线驱动没有 .sched_scan_start。net/mac80211/cfg.c 3320 在缺少驱动回调时返回 -EOPNOTSUPP，保留 config_wifi_background_scan_support=false。
- A17 WifiScanningServiceImpl.java 2729–2738 的软件路径同时要求 config_wifiSwPnoEnabled 和 wifi/software_pno_enabled。实机分别是 false 和未设置，后者由 DeviceConfigFacade.java 424 默认取 false。启动软件 PNO 后框架在 CMD_START_PNO_SCAN 中调用 handleSwPnoScan，再执行原生调度。
- [idmap2](map.log) 按 Vendor 策略只映射一个资源，目标为与实机 SHA-256 相同的 ServiceWifiResources.apk（7390b0d3f37d9faba85da6fc22853227a2944e7ea6e3d7965a42d6e4062a2216），编译资源值 true。[ckati 局部解析](selection) 包含 TB371FCWifiPno 和 system/etc/device-config-defaults。未运行全图、没有刷入。
- SystemServer.java 1674 在安装系统 Provider 后启动 DeviceConfigInit.Lifecycle，后者在 SDK V 及更高版本调用 DeviceConfigBootstrapValues。此机 SDK 37，/system/etc/device-config-defaults 缺失，对应处理命名空间目前为空。该入口只解析一次。正式产品合并前要检查系统是否已有默认文件和处理记录，不得覆盖已有键、清数据或运行 device_config put。

## 后续验收

只能在授权的配套 system 和 vendor 阶段正式接入。上机确认三个开关为 false、true、true。熄屏断开后观察框架 Starting Software PNO、首次扫描、新关联、DHCP、默认网络及 VALIDATED。期间不能发手动扫描。另做拔线后 s2idle 前后测试，复核耗电和唤醒次数。
