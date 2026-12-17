# TB371FC 无 TF 开发启动

2026-12-03，北京时间。研究分支 exp/ack156-hardware-qualification。

172 三份 USB 载荷通过板端校验，Android 首阶段随后按 DT fstab 把 system 错当为 ext4。173 把 DT fstab 的 system 改为 EROFS、只读。相同载荷连续两轮取得认证 ADB 和 boot_completed=1，分别用时 289.96、288.88 秒。均在 ADB 请求后回同机 Fastboot。

174 只将测试 data 从 2 GiB 缩至 1 GiB，28 项路径的内容和元数据一致。三份 USB 载荷和展开后的 data 均通过板端 SHA-256。实机用时 242.23 秒到认证 ADB，266.34 秒到 boot_completed=1。data 展开和校验从约 71 秒缩到 37.21 秒。三轮均没有 SD 块节点，system/vendor 从 RAM 以只读 EROFS 挂载，data 是 RAM ext4。

174 recovery 84,230,144 字节，SHA-256 b4f3fadd91c8bff995dfbbf5586dfa85eb1de805f4820daef81ca7765b677f3a。本机 D:/capture/test-174-ack-usb-data1g/tb371fc-android16-firststage.img。大镜像沿用本机路径。设备最后在同机 A 槽 bootloader Fastboot，174 保存在 recovery_a。该测试只写 recovery_a。

进展、复现和证据索引见仓库 docs/PORTING/BOOT-AND-USB-NATIVE-PLAN.md。下一项速度对照是 system 边接收边校验，保留完整 SHA-256。174 的 system 传输后校验用 24.32 秒。UFS 已只读核对实机 super 及 AVB 前缀资料，独立启动和持久化待测。
