# TB371FC 交接 · 2026-12-04 · 214–218

研究分支 `exp/ack156-hardware-qualification`，提交 `905ae11803a7841cd6e6e1b108a558c496069897`，已推送。所有完整镜像和原始日志保存在本机 D:/capture；metadata 分区备份只留本机。

- 214 从 `boot_a` 普通启动 213 的 ACK 载荷，写入整块 96 MiB 补零镜像，约 10.56 秒后回 Fastboot，CDC 为空，ADB 未出现。原 TWRP 独立在 `recovery_a`，候选及回退都经 TWRP 核对整分区摘要。
- 215 直接从 recovery_a 启动同一 ACK，机内 UFS system/vendor，物理 UFS 六 LUN / 97 节点保持只读。可写 RAM ext4 `/metadata` 成功挂载，vold 越过此前的密钥目录报错并回退到普通密钥生成，后来对物理 userdata 的写请求被只读保护拒绝。FBE 可写重挂、用户 0 和桌面待验。
- 216 确认普通启动通道仍工作。4.19 对照从 `boot_a` 运行，24.282 秒后 ADB 读到专属标记，再自动回 Fastboot。217 在 214 的 96 MiB 基线仅把 `panic=10` 改为 19，约 14.77 秒回 Fastboot，CDC 仍为空。变化约 4.2 秒，未匹配 9 秒配置差。218 紧接着用原 213 从 recovery 启动，ramoops 正常注册，pstore 没有留下 217 的记录。
- 已把具名、首阶段只读 metadata 写进仓库正常 fstab 生成入口。离线验证默认 DT 内容与 212 实机镜像相同，显式可写配置使用同版 vendor fstab，且错误的 sda11 路径被拒绝。
- 末态 TB371FC-UNIT-A，A 槽，原 TWRP、root ADB。boot_a 回到接手时的整分区摘要 `123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626`。recovery_a 为 `2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`。可见 TWRP 自己会 RW 挂载 metadata，本轮 ACK 使用实体 UFS 只读保护。前后 metadata 哈希变化的 ext4 细节在证据中，候选的 vold 子目录没有出现在实体分区。
- 下一步在两条线继续。普通启动的交叉排查应聚焦一条能在 USB 之前直接证明 ACK 执行的观测路径，或找出 ABL/内核交接的可测差异。FBE 先把 /data 测试也隔离到可格式化的空白卷，验证 dm-default-key 挂载，再把相同布局转入有实机回退的实体路径。保留正式目标从 boot_a 直接启动机内 UFS，无 TF、无逐次 USB 载荷。
