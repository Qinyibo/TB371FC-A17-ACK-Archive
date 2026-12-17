# Gemini 桌面 APP 离线交叉复核留档（2026-12-16）

- 会话：OpenCode-1216-A，接班号 93；仅离线复核，未请求或取得刷机授权。
- 方式：Windows 主机 `Gemini.exe` 桌面 APP 新对话；通过键鼠/剪贴板粘贴自包含复核包并 Ctrl+A/C 读取完整回复。窗口截图 `gemini-sent-1.png`、`gemini-wait-1.png`、`gemini-wait-2.png`。
- 输入复核包：`gemini-review-prompt.txt`（7,688 字符，UTF-8）。
- 回复原文：`gemini-response-20261216.md`（从剪贴板提取，10,320 字符）；原始剪贴板 `gemini-response-clipboard-raw.txt`（含提问与回复）。
- 覆盖：#09 CHG02、#07 电源键、#36 DP 回滚、#03 DWC3 诊断、#10 SMB1396 skip-hw、#01 LPM02，以及 #43/#APEX/#HALL/#05/#02/#06 其他离线结论。

## Gemini 裁定摘要

| 题号 | 裁定 | 关键意见 |
|---|---|---|
| #09 | **需补证，暂不建议送审上机** | 资源布局方向正确；但 fbcon 只能解释光标不能解释背光未灭/未断电；离线重打与 PNO01 字节哈希不同需核 AVB/verity/分区大小/块对齐；需核 `battery_scale.png` 像素尺寸/颜色/交错 6 帧结构；先用只读判据分流“原内核未关完/进 charger 服务失败/无首回调/纯绘制失败”；长期应走正式 Soong 构建。 |
| #07 | **可保留，暂缓改码** | 同意不与 #06 并案、不做猜测性修改；`regmap_read` 失败静默返回 IRQ_HANDLED 是潜在真实隐患（需现场证实“IRQ 增但无 event0”后再加限速日志）；软件 debounce 也可能静默丢弃；AVC 仅是观测权限问题；给了单次物理短按前后的最小采集点与判据。 |
| #36 | **需修改，不可直接上机** | `on_stream` 直接 `deinitialize_mainlink` 存在与后续 DRM disable 的双重关钟/OPP/PHY 生命周期风险；`enable_mainlink_clocks` 部分失败可能泄漏时钟/OPP；三个 hunk 跨阶段耦合，应拆分/修正回滚边界，使每函数只回滚自身资源。 |
| #03 | **可保留，上机前补静态核对** | 诊断方向正确；需核对旧补丁 `soft_connect` 失败路径 IRQ 泄漏/重复注册以及 ep0in 失败逆序清理；`core.c` soft_reset 返回值检查另立单变量；给出 DEPSTARTCFG/DEPCFG/DEPXFERCFG 失败区分判据。 |
| #10 | **需修改，强烈同意保持泵禁用** | 最严重：`smb_hw_init` 半途失败时 `hw_initialized=false`，remove/shutdown 跳过停泵确认；enable sysfs 与 poll_work/remove/shutdown 存在并发竞态；需三态 `HW_UNINIT/HW_INIT_FAILED/HW_READY`、初始化失败立即安全停泵回滚、统一 mutex、先 `cancel_delayed_work_sync` 再停泵；补充夹具负例。 |
| #01 | **可保留，建议暂缓上机** | `snps,usb2-gadget-lpm-disable` 精准作用于 gadget USB2 LPM，不影响主机/充电/唤醒，仅略增空闲链路功耗；但历史停传未证明根因是 LPM，且当前更靠前阻塞是 #03，待 #03 诊断后再做 QMP01 vs LPM02 对照。 |
| #43/#APEX/#HALL/#05/#02/#06 | **可保留** | 未发现过度推断；同意只补实时留证、不改系统/APEX/init；#HALL 的 vendor 传感器→uinput SW_LID 桥方向合理；#05/#02/#06 继续等现场安全条件。 |

## 优先顺序（Gemini 建议）

1. **第一优先 #03**：补静态核对 `soft_connect` 失败路径 IRQ 清理后，作为零行为风险的诊断候选优先送审。
2. **第二优先 #07**：无需改镜像，现场窗口按“单次物理短按前后同步采点”执行。
3. **修改后再送审 #10、#36**：先消除上述安全/生命周期缺陷。
4. **暂缓送审 #09、#01**：先补证/等待 #03 现场诊断。

> 本留档仅为离线交叉复核意见，不构成刷机或上机授权；任何刷入前仍须重新核对当前设备/哈希/回退并再次走 Gemini 刷前复核。
