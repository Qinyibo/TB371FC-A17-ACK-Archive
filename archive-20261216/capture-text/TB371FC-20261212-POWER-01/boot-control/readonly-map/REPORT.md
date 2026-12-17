# TB371FC M1 · A 槽 Boot Control 只读复核

2026-12-13 00:24，TB371FC-UNIT-A，spinel。当前 bootloader Fastboot，slot-retry-count:a=5、slot-successful:a=no，3750 mV。没有刷写、重启、切槽或修改任何块设备权限。

## 结论与边界

原厂服务执行的是一组匹配当前槽的 GPT 属性提交。用实机相同的 libboot_control_qti.so 与同机历史两份 by-name 清单交叉核对，39 个基名中有 22 对。按 A 槽预测涉及两个父盘。只有首个 sdb 提交有当前 Android 实机失败证据。其余项未在本轮写入验证，不能把预测当成授权清单。

| 盘 | 旧快照下本轮预计命中 | 证据 |
|---|---|---|
| sdb | xbl_a、xbl_config_a | 首项实测 sdb 主 GPT 头写入 EPERM，第二项尚未到达 |
| sde | tz、abl、hyp、keymaster、cmnlib、cmnlib64、devcfg、mdtp、mdtpsecapp、dsp、aop、qupfw、vbmeta、dtbo、imagefv、multiimgoem、multiimgqti、boot、modem、bluetooth 对应 _a | 历史快照与 22 对分区容量核对，boot_a 现场指向 sde11 |
| sdc | 旧 xbl_b、xbl_config_b 位于此盘 | A 槽仅检查同名 B 条目存在，不由此推断写 B |
| sda、sdd、sdf | 没有命中该表的历史 A 槽配对 | 不能以“存在 A/B 后缀”推断被服务更新 |

## 可追溯依据

- inputs.txt、loads.txt、functions.txt、select.txt、qti-update.txt、slots.txt。实际 vendor 的 libboot_control_qti.so SHA-256 为 017c26d0b43476e9391c9a756644243c133cbb2961192569791d46de0d12924f。
- 0xc39c 取当前槽，0xc428–0xc438 选择当前槽后缀和成功标记操作。0xc700–0xc738 复制表，0xc7b8–0xc7c0 按 72 字节遍历 2808 字节。0xc7f4–0xc848 依次检查同名两槽，0xc84c–0xc898 选当前后缀。0xc8e0–0xc8f4 涉及主副表，0xc924、0xc934 调用更新 CRC 和提交。提交失败则不进入下一项，不能指望整组原子回滚。
- audit.py、audit.log、targets.tsv 记录精确版本以及 D:/capture/state-forensics-209/ 里的 byname_bootdevice.txt 和 byname_plain.txt。两表在所有候选项上的映射一致。使用 getvar-all-now.txt 核序列号、产品、槽。size-check.py 只读 getvar all，size-check.tsv 核对原始与当前名字和容量。实测历史和当前各 91 个分区名与大小，没有不同，22 对匹配。Fastboot 的名字和大小无法证明当前 Linux 父盘编号、GPT 内容或写权限。
- 现场证据为 ../a17-gpt-auto/{hal.txt,syscalls,state.txt} 及 ../a17-gpt01/first.txt。独立审查 5f857d72d0094c28cbe516cbc3a0c79c 仅复核推理边界。

## 进入后续实机工作前

必须先等机主裁定和电量达标。重新只读检查当前分区名称、major/minor、两盘身份与逻辑扇区、主备 GPT CRC、分区表内容一致性，并保留同机恢复材料。确认服务的实际目标与预测一致。任一项不符即停止。权限变化必须限定原厂后端所需范围。父盘开放会扩大原始磁盘访问面，即便子节点只读也不能把它说成“只能写 GPT”。本轮没有提出对其他盘放开写权限或手工修改 GPT 的方案。

成功必须验证 Android 自动调用、无回写失败、A 槽成功位、两份表 CRC、非目标属性及 B 槽不变、再次开机重试不下降。此表只针对当前版本的 markBootSuccessful，不外推 OTA、切槽或其他设备。
