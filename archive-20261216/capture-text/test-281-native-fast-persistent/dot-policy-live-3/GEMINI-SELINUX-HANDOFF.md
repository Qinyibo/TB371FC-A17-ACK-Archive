# TB371FC · 281 策略排障交接
- 资格分支远端 3088790cee5f42308b6cefc906d6a54862047452。研究/协作对照头分别为 8ed7cac 与 b4129da。真机仍在原 TWRP / A 槽，三块原始分区在回退后读回一致。
- 281 候选 ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112。本轮只改采集器，开机 47.28s；确认软件 KeyMint 和 Gatekeeper 实际注册，同时取到 permissive=1 下的真实 AVC。
- KeyMint 进程域仍为 hal_keymaster_default。IKeyMintDevice/default、ISharedSecret/default、IRemotelyProvisionedComponent/default 在 service_manager add 被拒；Gatekeeper 的 SharedSecret/gatekeeper add 及 keystore 对该服务的访问是独立问题。旧 poweropt-service 仍被标 vendor_file 且无域迁移，不混入安全 HAL 第一轮改动。
- 真机 policy tar 共 19 个文件，18 个可比项与 258 字节一致；其中所有严格编译的 10 个 CIL 源以及三组匹配标记已覆盖。实际内核导出与 vendor 预编译文件的长度及格式相同、字节不同，不能仅靠 SHA-256 差异断言实际采用了运行时编译。
- 原始严格编译 1617/24（neverallow/neverallowx）；只移除旧样本中 phhsu_daemon 主体的 146 条直接 allow/allowx，对照 377/0。再只将现实软件域加入两个 AIDL KeyMint 属性，仍 377/0；归一化临时文件路径后失败位置完全相同。角色方向没有新增已报失败位置，但没有产出合格策略，也没有试刷。
- 交叉排查问题：怎样从与当前 Android 16/GSI 匹配的设备产品源重建 vendor 导出的公共 30.0 映射与干净 system_ext，把 AIDL KeyMint、Gatekeeper SharedSecret 以最小规则接入，并逐项消除剩余 377 个冲突？请先挑一个对应源文件、行号和最小严格编译对照，不建议跳过 neverallow 或直接真机 setenforce。
- 证据：本目录 live-policy-compare.json、live-security-evidence.txt、strict-live-keymint-role.log、offline-role-only-delta.cil、dtbo-transaction.log；基线对照在相邻 dot-repeat-2。原始策略不会推 Git。
- 独立真机下一项：完全拔线冷启动，须现场断开线、关机、按电源，并在画面出现后晚插 USB 读取 boot ID/uptime；现场前设备保持原 TWRP，不留临时分区待人。
