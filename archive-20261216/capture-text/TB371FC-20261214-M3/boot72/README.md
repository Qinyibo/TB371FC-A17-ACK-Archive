# Boot72 · PD 高电压输入限制（2026-12-14）

## 改动

- 基于 `boot67/boot-pd67.img`，仅替换 ramdisk 的 `lib/modules/qcom_pmic_tcpm.ko`；kernel、DTB 和其余 189 个 ramdisk 条目与 Boot67 一致。
- 模块：`qcom_pmic_tcpm-pd72.ko`
  - size 36,416 B
  - SHA-256 `6d37758b1e4829e06322c3bacc012221ffc9f51ee2ccabe8605ec043db6dfdc1`
- 源码补丁：`0008-typec-pd-hv-current-guard.patch`（commit `a10a851dc`）
  - PS_RDY 时按实际档位写 SMB5 `USBIN_ADAPTER_ALLOW_OVERRIDE`（9V/12V；PPS 连续）
  - 高电压 PD 输入功率上限 18W
  - 高电压 PD 合约期间关闭 AICL，sink 停止时恢复并把电压允许清零
  - 5V/非 PD 仍保留原厂 3A/AICL 行为

## 镜像

| 对象 | 大小 | SHA-256 |
|---|---|---|
| `boot-pd72.img` | 31,608,832 B | `55cde1be3e8c96a70b4d89515d3a6cb04a61725925a70bb3533248a22969133c` |

已刷入并回读校验一致。Boot72 在电脑 USB SDP 冷启路径正常；但荣耀 65W PD 源**在热插拔的 5V→12V 转换下仍会掉 VBUS**，18W/AICL guard 不够，后续由 Boot73 的 SMB5 high-current mode/ICL override 修复取代。
