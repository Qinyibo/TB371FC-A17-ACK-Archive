# TB371FC 226 · 原 TWRP 与 vendor 已恢复

诊断回退失败后，主机再次识别到 TB371FC-UNIT-A 的 A 槽 Fastboot。原 TWRP 与 899739648 B 的旧 vendor 已恢复并整块回读。boot_a 与实体 misc 整块回读也与预期一致。设备回到原 TWRP。

证据在 vendor-restore.log、restore-readback.txt，分支修订 5e59291。已核对机内 GSI 带基于 ro.boot.tb371fc_usb_adb=1 的诊断 ACM/ADB 规则，226 未带该参数。下一候选保留 ADB 认证并记录晚期回退调用。