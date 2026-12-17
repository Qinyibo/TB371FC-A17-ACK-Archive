# TB371FC 187 · 独立救援预检

研究分支 exp/ack156-hardware-qualification，提交 12047b4b60751e552cdcbcbe705c6d44a247937f。

- fastbootd 在被动 PnP 观察及串行查询下仍掉线，重复出现 Windows USB 错误 31。自动回同机 bootloader。
- 普通 TWRP 3.7.1_12-0 两次独立进入 root ADB、A 槽。第一轮回读原 recovery_a 和 super 前缀，第二轮找到 system_a/vendor_a 的未挂载映射，在同一 TWRP boot ID 内读完整 system_a，历时约 57 秒，SHA-256 与离线回退来源一致。两轮均由 ADB 自动回 Fastboot。
- 主机提取脚本支持目标分区流式核对或生成单个镜像。真实 system_a 只核对，product_a 实际提取后读回。完整日志 D:/capture/test-187-ufs-rollback-preflight，仓库 evidence/android/ufs-native-187-recovery-path.txt。
- 未执行分区写入。当前平板 bootloader Fastboot，最后读数 3683 mV，低于本项目 3700 mV 刷写预检。先等可刷条件，再做 183 直启。整个 186 冷启和独立单分区恢复写入仍待验证。
