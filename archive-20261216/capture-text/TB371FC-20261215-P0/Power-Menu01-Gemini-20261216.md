# TB371FC Power-Menu01 · 2026-12-16

本地提交 510421febda24bf6600e0813b9c5ff2c14a517b5。基线 WR01 + UG01。机主确认长按电源键已经弹出关机和重启。

- 真机原设置 power_button_long_press 未设置，Android 默认资源 5，策略为 LONG_PRESS_POWER_ASSISTANT。用系统原生设置 1 测试后策略为 LONG_PRESS_POWER_GLOBAL_ACTIONS；短按仍熄屏，超长按动作未改。保留机主已验证的设备设置。
- 代码只在已有 TB371FCFramework Vendor RRO 增加一个 integer。以在机相同 SHA 的 framework-res.apk 构建，public/vendor 策略 idmap2 在三种配置都解析出 1。原 144 Hz、导航栏及 UDC 映射保持一致。系统已选偏好优先。当前 UG01 仍为旧资源，未来实装需在无显式覆盖时验证默认值。
- 自检使用 PhoneWindowManager 原生资源与设置观察器，未引入脚本、服务或双实现，无旧服务待删除。当前机长按与候选镜像默认值分开验收。未执行关机，闪烁光标是另一问题。证据 D:/capture/TB371FC-20261215-P0/Power-Menu01/ 和 USB3/Link01/Antutu01/power-long-0{1,2,3}.txt。
