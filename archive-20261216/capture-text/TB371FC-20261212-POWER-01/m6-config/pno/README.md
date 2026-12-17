# C208 熄屏断网复现及 A17 离线候选

保持有线 ADB，已保存 Wi-Fi 处于默认联网状态，从研究仓库根运行
`python -B aosp17/device/lenovo/tb371fc/tools/check-wifi-cycles.py SERIAL --adb PATH`。
测试会切换无线网，连接丢失时不强行重启，最后请求恢复启用。请先确认设备和使用窗口。
C208 只改变屏幕状态，未改 Wi-Fi 服务。熄屏下第一轮关闭再打开，40 秒未取得默认网络，65 秒复核无 IPv4。
Wi-Fi 服务记录 PnoScanListener onFailure: reason: -3 description: not supported。
唤醒后 8.4 秒复核已连网。保持亮屏，同一测试通过 10/10，重新启用到验证耗时 2.00–2.20 s。再熄屏后已连接的网络仍在。
见 ../c208-pno.log 和 ../wifi-c208-awake.log。没有把这组结果外推到漫游或整机深睡。

## 依据

- A17 packages/modules/Wifi/service/java/com/android/server/wifi/scanner/WifiScanningServiceImpl.java:2729 判断硬件 PNO，随后分别读取 WifiGlobals.isSwPnoEnabled() 与 DeviceConfigFacade.isSoftwarePnoEnabled()。任一为 false 时不会选择软件扫描。
- 实机 dumpsys wifi 的 config_wifi_background_scan_support、config_wifiSwPnoEnabled、mSoftwarePnoEnabled 全为 false。DeviceConfig wifi/software_pno_enabled 未设置，源码默认 false。
- 驱动 ath11k 的 WoW 网络检测有 16 个匹配槽，未实现常规 .sched_scan_start。net/mac80211/cfg.c 的 ieee80211_sched_scan_start 在没有驱动回调时拒绝请求。不要谎报支持硬件 PNO。
- 这是 AOSP 自带的 SwPnoScanState。扫描次数、周期及移动状态沿用 A17 默认配置。此模式存在额外唤醒成本，需单独测耗电。

## 离线候选，尚未集成或刷写

将本目录下 TB371FCWifiPno、device-config-defaults 与 pno.mk 对应放入设备树 wifi/pno/。
仅在干净配套构建时继承 pno.mk。若产品已有 system/etc/device-config-defaults，按键合并，禁止覆盖现有定义。
本次 C208 未安装该文件，DeviceConfigBootstrapValues 命名空间为空。AOSP ConfigInfrastructure 中的 DeviceConfigBootstrapValues 只在未处理过时读取 /system/etc/device-config-defaults。不要清数据或加开机命令来绕过一次性读取。
禁止单刷 vendor 期待两项一起生效。当前授权不写 system。保留有线调试，未使用 device_config put。
主机 aapt2 + idmap2 已按 vendor 策略检验实际 Wi-Fi APK，SHA 与现机一致。只有一个资源映射。见 map.log、values.log、sha256.txt。测试 APK 未签名，不可直接安装。设备端尚未验证配置被读取。

## 配套构建后

检查三个开关依次为 false、true、true。保持熄屏，重测新网络 ID、默认路由、IPv4 和 VALIDATED，记录原生调度触发时间，超时按系统配置单独记录。取醒屏次数与同负载耗电对照，不拿常亮时延作待机功耗结论。不得关闭锁屏、反复注入唤醒或伪造扫描结果。
