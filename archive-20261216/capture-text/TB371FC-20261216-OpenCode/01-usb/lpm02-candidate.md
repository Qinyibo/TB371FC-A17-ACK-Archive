# #01 有线大文件停传 · 离线证据核对与基于当前 QMP01 的 LPM02 隔离候选

- 时间：2026-12-16（OpenCode-1216-A，接班号 66）
- 类型：离线证据核对 + 隔离 boot 候选构建与静态验证；未访问设备、未刷入、未改产品源码树/Git、未重跑会断联的大传输。
- 证据：`D:/capture/TB371FC-20261215-P0/` 下 `Gemini-4/01-USB-DWC3.md`、`Link01-Gemini.md`、`Link01-Queue-Gemini.md`、`Link01-IN-Dock-Gemini.md`、`USB-Bright01-Gemini.md`、`USB3/`、`USB3/LPM01/`；`TB371FC-A17-LONG-RUN-V3.8-UNATTENDED-20261216.md` #01 条目。

## 1. 现有证据核对（不重复实验）
- 历史反例（不同窗口，SS03 + UG01 等早期基线）：`off-c` 主机完成 97,609,182 B、板端 97,740,254 B（板端领先 131,072 B，在途 [262176]）；`cmd-1g` 主机完成 123,279,778 B、板端 123,394,466 B（领先 114,688 B，在途 [375744]）。板端已回填 8 个 16384 B 接收项，DWC3 中断停在 3981，亮屏未恢复；原失败路径为 `adb push -Z` 到 `/dev` 临时内存，绕过 UFS。
- 恢复样本：六段完整采样中 17 次软件队列归零，15 次恢复；故障首笔回填 227/923 µs，早于最长可恢复空窗 1707 µs，不能用固定延时/超时或单纯队列深度解释。
- 亮屏正向：`bright-01`（60d697b6b）109,772,800 B 双向 SHA-256 一致，写 21.55 MB/s、读 19.76 MB/s，UCX/EP1 完成字节 109,837,718，三次空窗 266/45/566 µs 均恢复；反向读 1 GiB 两轮通过（high-speed USB 2.0）。
- 结论边界：现有证据不能证明是主机停止发送、USB 事务未恢复、DWC3 接收队列丢进度还是 FunctionFS/adbd，也不能证明根因是 USB2 硬件 LPM 退出；LPM01 的 `snps,usb2-gadget-lpm-disable` 只是待验证的单变量假设。
- LPM01 旧候选 `USB3/LPM01/boot-lpm01.img`（31649792 B，`db42adf7...`）基于旧 SS03 基线且早期构建；按 V3.8 不应直接刷，需按最新实装重建并过门禁。当前设备已验证运行的 `boot_a` 是 `boot-qmp01.img`（#04 QMP01，SHA256 `3a376b41...`），所以本轮基于它重建只加一个 DTB 属性的离线候选。

## 2. 新隔离候选 `boot-lpm02.img`
- 构建脚本：`D:/capture/TB371FC-20261216-OpenCode/01-usb/build_lpm02.py`
- 基线：`D:/capture/TB371FC-20261216-OpenCode/04-qmp/boot-qmp01/boot-qmp01.img`
  - size 31,657,984 B，SHA256 `3a376b41672bd28a7bafb423257abe2fcdf22b0468c5a18b66cac09297e388e6`
  - kernel SHA256 `edad336f...`，ramdisk（含 QMP01 模块）SHA256 `1614487c...`，base DTB SHA256 `9e189187...`
- 唯一改动：在 DTB 的 `/soc@0/usb@a6f8800/usb@a600000` 节点增加布尔属性 `snps,usb2-gadget-lpm-disable;`
  - 规范化 DTS diff：`dts_diff_added_lines=1 removed_lines=0`，唯一新增行 `+ snps,usb2-gadget-lpm-disable;`
  - base DTB SHA256 `9e189187...` → candidate DTB SHA256 `57b7ed4cce66d1e3052c6f9f16b9b2912db4fda8d9d0246e910b0c365c0df331`（size 126,637 B）
- 静态验证：
  - 基线空重打 `empty.boot identical=True`；
  - 重新解包候选 `verify args_same=True kernel_same=True ramdisk_same=True dtb_same=True`；
  - 候选大小 31,657,984 B（≤ boot_a 100,663,296 B），SHA256 `75fe5ffeb1bf01822a5f2100ca3f5b92a5819bed5218a3bfcb5627674b40ae31`；
  - 产物路径：`D:/capture/TB371FC-20261216-OpenCode/01-usb/boot-lpm02/boot-lpm02.img`
- 风险/边界：候选未做启动、未做 USB 大文件/供电实测；未生成实际 boot_a 回退以外的改动；未提交、未打包 vendor、未刷入。按 V3.8 #01 要求，只有事件证据指向 USB2 低功耗退出且具备安全现场、无线旁路、回退与 Gemini 刷前复核时，才可做单变量对照；对比需记录亮屏/熄屏原失败大小与 1 GiB 双向哈希、多轮次数、吞吐、最长无进展时间、异常恢复与功耗代价。

## 3. 与 #03 的区分
- 本候选只改 DWC3 gadget 对 USB2 LPM 的 DTB 开关，不触碰 PHY/QMP/角色切换/charger，也不是 #03 ep0out 的修复；#03 诊断补丁和 #04 QMP01 保持独立，不混刷。
