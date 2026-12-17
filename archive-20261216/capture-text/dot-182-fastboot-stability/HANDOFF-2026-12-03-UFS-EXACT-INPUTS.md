# TB371FC A 槽回退材料复核

179 的真机读回作为比较基准。此前只完成 vendor 实机原始备份；Windows 发布目录中的同大小镜像并不能代替一致性验证。

本轮依循原始 v1.9.2 构建脚本，找到仍保留完整文件的 WSL 构建缓存，重新流式计算四个分区镜像完整 SHA-256。四个文件均与 179 真机摘要完全一致：system_a、system_ext_a、product_a、vendor_a。第五个 odm_a 与已逐块验证的 R108 R5 本机归档流式输出一致。合计五个 A 槽逻辑分区都有精确内容来源，不再需要为这五个分区重新发起全盘读取。原始镜像和全量日志留本机，另单独归档本机路径。

以上是**内容层**回退材料通过，不等于已验证能安全写回。181 的 fastbootd USB 连接仍抖动，182 的 bootloader-only 对照很稳。充电后先用现有 TWRP 做不写分区的 fastbootd 稳定性对照（不运行 libusb 描述符扫描，单个只读客户端，结束确认回同机 bootloader Fastboot），再推进 ACK 只读 UFS 探针。没有充足电量和可重复的独立回退，不能修改 Android 逻辑分区；不要整写 super。

证据：evidence/los23/local-test-179-ack-ufs-rollback/ufs-live-probe.txt（真机基准）；evidence/android/ufs-r5-logical-sources.txt（R5 归档流式输出）；本机 test-182 核对日志及布置说明。

## 本机索引

system_a、system_ext_a、product_a、vendor_a：Ubuntu-24.04 /root/tb371fc-v192-fullrom-20261128/kernelsu-images/ 下按分区名命名的 .img。vendor_a 还有 179 真机原始备份 D:/capture/test-179-ack-ufs-rollback/vendor_a-v192.raw。本机日志 v192-exact-verification.log 和 verify-v192-exact.sh 对应可重跑的 SHA-256 对照。odm_a：D:/TB371FC-release/R108-R5-reflash-20261122/super-parts-32m，仅使用其中匹配的逻辑分区内容，不整写 super。
