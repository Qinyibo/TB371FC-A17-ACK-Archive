# TB371FC WR01 真机接续

本地实测记录 17bc1d58bcaca3a61acd4afc8ccc0731fe3a07de。仅 boot_a，UG01 不变。D:/capture/TB371FC-20261215-P0/WiFi-Recovery01/boot-wr01.img 共 31649792 B，设备读回 SHA-256 35ca16aed81b68a85f05187cad5a6e361c0f6e399719e8f0ff26e97129158c44。回退 boot-ss03.img。运行 119/119 Build ID 匹配，6832 项导入无冲突，VINTF COMPATIBLE。未解锁前自动关联、IPv4、DNS、HTTPS 200、无线 ADB 均通过。

正常 PCI 解绑与重绑温控设备 5→4→5。亮屏 90 次提交成功、90 条 ACK，接线熄屏 45 次提交成功、45 条 ACK，均为汇总，未触发深睡。证据 USB3/Link01/Antutu01/wr01-*。下次自然失联区分首次邻居不可达与 RDDM 后恢复失败。未强制制造故障，未宣称永久修复。

自检按单一硬件来源，去掉错误恢复清理，不改正常卸载、温控与超时，临时探针均移除。on-device/01-radio.patch 和 02-cooling.patch 在第二构建目录重编与实装模块一致。只提交已验现场，补丁暂不并入正式系列。
