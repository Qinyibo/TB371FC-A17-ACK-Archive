# Gemini v2 复审留档（2026-12-16）

- 会话：OpenCode-1216-A，接班号 108；仅离线复审，未请求/取得刷机授权。
- 输入：`gemini-v2-followup-prompt.txt`（4,241 字符），在 Gemini 桌面 APP 原会话追加发送，通过键鼠/剪贴板读取完整回复。
- 回复原文：`gemini-v2-response-20261216.md`；原始剪贴板 `gemini-v2-clipboard-raw.txt`；截图 `gemini-v2-sent.png`、`gemini-v2-pasted-2.png`、`gemini-v2-wait1.png`。

## 复审裁定

| 项 | Gemini v2 裁定 | 意见与我们处理 |
|---|---|---|
| #10 v2 | **可保留**（需确认 INIT_FAILED 不无限重试；继续 enable=0） | 三态/rollback/remove 停泵/锁序已闭合；发现我们 v2 初稿在 enable=true 且 INIT_FAILED 时每秒无限重试初始化，要求锁存到显式禁用再启用。已离线修正：加 `was_disabled`，enable=true 时锁存 INIT_FAILED、不访问硬件；一轮 disabled 后重新 enable 才重试；夹具增加锁存/重新武装断言，25 项通过；重新 Werror 编译（补丁 `d80d4b04…`、源 `85f54f97…`、模块 `ce97c5e9…` 423,904 B）。此最终小修尚待 Gemini 再次确认，不改变 enable=0。 |
| #36 v2 | **可保留** | on_stream 仅清 pattern/关 pixel clk/清标志、不写 SEND_VIDEO，不再 deinitialize_mainlink/opp0，已与 DRM disable 生命周期对称；enable_mainlink_clocks 仅 phy_power_off 不 phy_exit/init 正确；无需再拆分，上机重点观察训练失败后拔坞再插的 clk/OPP/phy 计数无 WARN。 |
| #09 CHG02 | **产物静态门禁通过；问题仍需补证** | PNG 6 帧与 AVB/verity/尺寸静态门禁已补足，CHG02 候选无静态硬伤；但不能据此推断历史关机故障是缺资源，仍需现场记录 ro.bootmode、vendor.charger 状态/退出码/AVC、关机末期内核日志与 PMIC reset reason、VBUS/插线/首回调等分流四类原因。 |
| #03 | **可保留** | 确认为当前现场首选零行为风险诊断候选；`gadget_bind_driver` 失败路径 `udc_stop->free_irq`、ep0in err1 清理均无遗漏；core.c soft_reset 另列。 |
| #07/#01/#43/#APEX/#HALL/#05/#02/#06 | 前次可保留，无新变化 | 继续等待现场/专项条件；不自动操作设备。 |

## 状态

- 本轮仍无设备操作、无刷写、无提交；设备保持 `QMP01 + PNO01 + MEDIA32`，SMB1396 `enable=0`。
- 下一步可继续离线核对 `#08/#39` 等剩余题号；`#10` 最终锁存小修送 Gemini 确认后再视为就绪候选；所有真机项仍待现场安全条件/专项授权。
