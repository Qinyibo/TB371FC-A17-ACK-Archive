# TB371FC 186 · 精确回退来源

提交 6d979e8e7f564650ceb49050bd51c6403621a1f2，exp/ack156-hardware-qualification。

找到旧刷机日志引用的本机 v1.9.2 FullROM，而不是只含模块和 boot 的免双清包。原目录是 <HOST-HOME>/Documents/Codex/2026-11-28/lenovo-tb371fc-memory-optimization-rom-rom/work/TB371FC_ColorOS16_v27_r108_KB53_v1.9.2_KernelSU_FullROM_20261128。

现有 sparse 分块 385/385 哈希通过。从有效 liblp 元数据直接读取五个 A 槽逻辑分区。完整 SHA-256 与 179 的同机读回全部一致，boot_a 和两份 vbmeta 也匹配原机。未复制大镜像。

证据 evidence/android/ufs-native-186-exact-rollback.txt，原始验证输出 D:/capture/test-186-ufs-recovery-audit。只验证源文件，未执行原包的刷写程序。后续须实测独立 recovery 单分区恢复能力，再做任何机内写入。
