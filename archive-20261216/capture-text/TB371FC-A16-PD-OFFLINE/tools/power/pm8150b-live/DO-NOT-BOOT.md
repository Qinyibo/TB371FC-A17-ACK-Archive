# 第二次离线复审：旧 PD5 boot 暂停上机

**禁止刷入或启动之前的 `boot-unified-pd5-TEST.img`。** 原候选及哈希保留仅供复盘；未连平板、未写设备。

1. 固定 5 V/500 mA 的 sink PDO 限制的是协议请求。ACK 6.18 Qualcomm PMIC Type‑C 驱动未实现 `tcpc->set_current_limit`，TCPM 会更新其软件显示值，但不会给 PM8150B SMB5 设置有效 USBIN ICL。现存实机基线已有 1.5 A 输入限值记录，不能拿 500 mA 合同当硬件限流。
2. 单一固定 sink PDO 也不能单独锁死 PPS。此版 TCPM 会从**电源**的 APDO 判定 PPS 能力，用户态可经 power_supply 的 `ONLINE` 请求启用；PPS 选择函数检查的是电源 APDO 与请求值。附独立保护补丁只在 connector 声明 `lenovo,fixed-5v-test-only` 时过滤非 5 V 固定档、拒绝开启 PPS/AVS。它不是 ICL 修复，**不放进旧 boot**。
3. 实际 boot 内嵌模块清单已包含五个模块、依赖顺序正确，不需补自启动。复审也从完整 14 项 `dtbo_a.img` 解出了 index 2，基线和候选都能通过离线 libfdt 合并；这与上轮验证的 395 字节 ordinary overlay 是两回事，仍须在目标机核对实际选择与有效树。
4. 解封条件：建立可验证的板级有效 ICL 回路，在建立合同前有明确保守有效限流，协商变化与插拔/硬重置时更新或回退；证明保留原厂充电保护与 OTG/USB 数据回归。随后才打新的测试 boot。不能靠伪造 sysfs 或盲写 ICL 达成。

附件保护补丁用实际 ACK 源码生成，单独保存。此次不改原 boot、回退、DTBO、vendor 或平板。
