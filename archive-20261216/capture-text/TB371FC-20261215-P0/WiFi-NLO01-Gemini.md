# TB371FC · 熄屏 Wi-Fi 与运行时 PNO

本地 df8d8659198d2837880f29572f7e49a565993f76 只提交实机能力核对。SS03 + UG01 未改。证据在 D:/capture/TB371FC-20261215-P0/WiFi-NLO01/。
- capabilities.txt 仅保存支持命令、开关及状态。支持 WoWLAN 网络检测，运行态没有 START_SCHED_SCAN。Android 两个 PNO 资源和软件 PNO 设备开关均关闭。驱动未接入运行态启动、停止或 WMI 结果回调。系统在已有的 -3 路径上还没向 wificond 提交请求。不要单改 RRO 或启用周期保活。
- associated-cache.txt 仅读关联对象缓存，AP TSF 52544.83 s，平板 7749.30 s，未满足反例。WiFi02 候选的 wpa_supplicant 与本机运行程序 SHA-256 一致，配置供已有关联的休眠唤醒用，未刷。
- nlo.patch 为未采用的主机实验，处理现有休眠网络检测中提交失败被忽略、接口清理错配和失败缓冲区释放。它不提供运行时 PNO，也没有证据表明该路径引发当前掉线。两次构建最终导出表相同，与锁定表相比 47 个 ath11k 导出 CRC 变化，流程停于此处。不得刷新 symvers.sha256 或混刷。检查 check1.log、abi.diff、scope.log、test-abi.log、check-cases.log。
- 自检以真实 wiphy、当前 AOSP 及同机 ELF 为准。候选用按接口记录取代全局标志，WMI 命令成功提交后才登记。主机故障注入验证失败、停止、恢复，119 模块依赖正例通过，新旧模块交叉的两个反例各拒绝 39 个导入。正式 ABI 门禁仍失败，未提交驱动。未采集网络标识，未执行主动扫描或手动断开。
