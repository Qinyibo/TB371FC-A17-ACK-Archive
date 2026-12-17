# TB371FC A17 P0B04 · 2026-12-15

本地提交 78ceeb5eacdd0ef6ef32c26fe1aecb8b6ee769cb。沿用 P0B03 和 WiFi01，新增 Launcher3 的 Vendor 静态 RRO，只关闭低清缩略图预加载，保留全分辨率和 8 个缓存位。未采用 SF 参数、绑核或修改 SELinux。

刷前临时热测 19/336 → 12/336 帧卡顿，重复读图 76 → 0。重启后正式 RRO 生效，热测 13/333，横滑 15/241，首次三次 11/172。真机 VINTF COMPATIBLE，115 模块对应，A 槽成功。未做全量 Soong 复编、真人观感和长稳。

vendor-p0b04.img 109236224 B，SHA-256 c781a32092259277dc083edf4c7979baabb94ebb9ef9b1d5be36fedc46d33380。证据在 D:/capture/TB371FC-20261215-P0/ 及仓库 aosp17/kernel/unified/P0B04-20261215.md。下一步分开检查首次高清上传与横滑合成，保留动画和 144 Hz。
