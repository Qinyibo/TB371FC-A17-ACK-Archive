# TB371FC · WiFi-Recovery01 · 2026-12-15

本地实测记录 e1d79553239d7d24b2f9feea5bf7172020f5eec4。SS03 + UG01 本轮未刷写。证据根 D:/capture/TB371FC-20261215-P0/。

- USB3/Link01/Antutu01/RESULT.md 记录亮屏跑分时无线掉线。无线末样本 1758.69 秒，1928.867 本地去认证，1937.597 固件 RDDM，1947.902 进入 FW_INIT_DONE 处理，1957.349 PMF QoS 返回 -108。普通开关未恢复，单次原生 PCI 重新探测恢复关联、IPv4、HTTP 200、有线与 TLS 同开机。禁止自动重绑。最初失联比固件崩溃记录早。
- 同目录 wifi-thermal-trace.txt 记录 Thermal HAL 每 2 秒调用 ath11k_thermal_get_cur_throttle_state。其与等待 reconfigure_complete 的启动流程都取 conf_mutex。若读者等待期间注销 cooling device，kernfs 可能等待读者退出。缺当时的阻塞栈，此因果关系待验证。
- WiFi-Recovery01/recovery.patch 参考 [上游无线设备生命周期补丁](https://lists.openwall.net/linux-kernel/2026/11/21/1375) 和 [温控设备补丁](https://lkml.indiana.edu/hypermail/linux/kernel/2611.2/20176.html)，只在隔离 ACK 树改 core.c。原始补丁 SHA-256 07566e38e918113a06f05e7eba9c87d061eb88206dd6288c8899e36b51bd9efc。去调试符号后模块 8b9764993c71ea06d2af9ef87feb073e994e682fbc7f1b19046e7a625dfe3532。
- WSL /mnt/aosp17/tb371fc-p0-clock-1215/wifi-recovery-01。只重编 core.o。device-gate.log 对在机清单仅变 ath11k，119 模块 6832 导入零冲突。统一复刻 gate.log 另有 4 个已知差异。配置 291 项零阻断，45 待审。六处回撤负例均拒绝。未验固件自恢复，不交未验补丁，不宣称断流已修。
- 自检以 SS03 模块 ID 与真实温控接口为准。去掉崩溃恢复期错误注销，保留正常卸载及初装清理，不关温控、不改超时、不加守护。下一步对齐同轮重启工作线程、注销、恢复完成与首次 PMF 指令，禁止故意制造固件崩溃。
