# TB371FC · 2026-12-15 · USB IN 与扩展坞

本地提交 `c6ac6cafd7666bb024e5e8ef076dbfef62b5f0e1`。SS03 + UG01，未刷写。

- 真机通过的范围为 USB high-speed、reverse 方向、设备临时内存到主机的有线 ADB 读取。两次各 1 GiB，熄屏 16.81 MB/s，亮屏 19.19 MB/s。各自两端 SHA-256 一致，UCX 事件无丢失。主机发往设备的 off-c 和 cmd-1g 停传仍未解决。不能外推 UFS、MTP 或 USB 3。
- 无外供时未发现 Type-C partner，旧 UDC 却显示 configured。外供后正反均可识别 DP partner，12 V/1.58 A 为合约值。DP active=no。normal 方向两段独立记录均有对端 DR_SWAP、本端 NOT_SUPPORTED、对端 NOT_SUPPORTED、本端 SOFT_RESET，随后重新建立合约。周期中位数分别为 671.434 和 670.635 ms。
- 下一步仅核对受电不变时的双数据角色，先验证 Android 角色上报及拔坞回连，再单独验证 DP。无授权不开 VBUS 输出。复位、断线与 PD 循环之间仍缺因果证据。
- 自检依据为两端哈希、UCX、TCPM 和 Type-C 的真实事件。仅补验收记录，无 ROM 代码变更或删除项，不新增服务、轮询或兼容桥。
