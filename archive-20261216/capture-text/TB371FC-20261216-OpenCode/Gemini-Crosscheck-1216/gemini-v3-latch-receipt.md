# Gemini #10 锁存小修确认留档（2026-12-16）

- 会话：OpenCode-1216-A，接班号 114；仅离线确认，不请求/取得刷机授权。
- 输入：`gemini-v3-latch-prompt.txt`（1,610 字符），Gemini 桌面 APP 原会话追加；键鼠/剪贴板读取完整回复。
- 回复：`gemini-v3-latch-response-20261216.md`（947 字符）；原始剪贴板 `gemini-v3-clipboard-raw.txt`；截图 `gemini-v3-pasted.png`、`gemini-v3-sent.png`、`gemini-v3-wait2.png`。
- 裁定：**#10 v2 可保留，当前无阻塞性安全缺陷，继续维持 enable=0 禁用**。
- 确认点：
  - INIT_FAILED 在 enable=true 时直接返回重调度，不再访问硬件/刷屏；
  - 重新武装在 `enable_lock + chip->lock` 同一持锁窗口内立即调用 `smb_hw_init`，失败立即回 INIT_FAILED+rollback，remove/shutdown 不会看到中间 UNINIT 而跳过停泵；
  - `!enable` 只置 `was_disabled=true` 不清 `hw_state`，禁用/关机卸载仍保留曾触碰硬件的 teardown 停泵确认。
- 非阻塞边界：
  - 单次 1s 轮询内 `enable 1→0→1` 快速切换不会被观察到 disable，因此锁存保持；偏保守故障安全，运维说明需保持 enable=0 至少一个轮询周期；
  - 单线程夹具覆盖状态机/锁序；未来受控启用前需内核态 LOCKDEP 验证 SMP 真实并发；
  - 电芯规格、MM8013 滤波窗口、硬件保护动作时延缺证前保持 enable=0。
