# TB371FC / A17 QPR2 / ACK 6.18.65 · 三项复核增量（2026-12-16）

WR01 boot + UG01 vendor 在机。只讨论以下三点，应用启动动画另案挂起。不要求操作设备。各给一个最有证据支撑的下一步、一个反例与停止条件，不改系统上游，不靠固定等待或永久提频掩盖问题。

## 1. SMB1396。禁止实机启泵，保持 enable=0

- 驱动 mm8013.c 的 VOLTAGE_NOW 来自 REG_VOLTAGE (0x08)，按 1000 × 读值返回 µV；CURRENT_NOW 来自 REG_AVERAGE_CURRENT (0x14)。寄存器名不能证明电压的实际采样窗口。未找到本板硬件保护动作时延、独立 IBUS、电芯和热边界的合格证据。当前驱动通过 delayed_work 在 active 以 500 ms、其他状态以 1000 ms 为名义延时，不是实时钟。活动状态能读取温度/过压/硬件故障等标志，不等于保护已实证。
- 宿主机运行实际轮询和停泵 C 控制流，替换 I/O。8 样本一阶滞后、限流延迟两周期且电压进入恒压区后没有继续请求升压。但旧候选在欠压和限流同时置位时，欠压分支先于限流判断，12 轮中有 11 次继续请求升压。新候选让限流覆盖两个升压分支，复测降至 0。两种保护同时置位是离线构造，不保证在硬件上可达。
- 回落请求连续失败，叠加拔出或过温，共 4 组 × 150 轮，均无新启泵请求，末态 IDLE 且缓存请求电压为零。拔出后重新插入那一段保持过温，未证明正常温度插回行为。回落持续失败且仍在线时保留 STOPPING。输入标志均未出现、平均值滞后时，仍有 1/4/10 次滞后升压请求，因此不能放行实充。证据在 PPS-Feedback03/combo/。
- 请仅评估还缺哪项关键硬件事实，以及现有“限流优先”是否遗漏其他软件升压入口。禁止推荐启泵或输出充电参数。

## 2. WR01 最近任务卡片内左右横滑

- 旧 P0B04 的 switch 脚本是屏幕底部快速切换应用。本次在最近任务界面中部直接滑卡片，两种动作不可拿来做版本 A/B。使用 5.7 秒 Perfetto，SF PID 586、RenderEngine TID 612。连续序号的 442 个 vblank 间隔平均 6.9444 ms。没有关闭动画。
- 三个手势窗口逐键关联唯一 Launcher VRI surface token 与 SF display token，共 318 个，22 个晚呈现，16 个 Display HAL，6 个 GPU Deadline Missed，最长连续两个晚呈现。包含两段手势间隙的整窗为 348 个，25 个晚呈现，18 个 Display HAL、7 个 GPU。晚呈现不等于丢帧率。
- tc_flush 在这次 RenderEngine 上最长 0.450 ms。旧版的 7.016 ms 尖峰未重现。采集有 perf_cpu_lost_records、2 个 discarded chunks，部分 composite 持续时间为 -1，不可强行关联或据此排除 GPU。dma_fence_signaled、drm_vblank_event、binder_transaction 确认可用，dpu_crtc_atomic_flush 未发现同名 tracepoint。
- 最想问：去掉高频 perf 栈采样，怎样用最少事件关联实际 HWC 提交、同帧 fence 的归属与目标 vblank？无法识别同一帧时请明确不可判断，不以时间窗口最大值替代因果关联。

## 3. 关机与充电 UI

- A17 healthd_mode_charger.cpp L324 绘制器为空则直接返回，L361 才写 batt_anim_.cur_level。L158 初始值为 0，L502 在 ro.enable_boot_charger_mode 未置真时比较 cur_level 与 boot_min_cap_。L560 无首份电池回调即不执行拔线逻辑。L617 起收到回调才将 have_battery_state_ 设真。当前运行中的正常 Android 未查到覆盖 10 秒拔线默认时长的属性。
- 旧 Vendor 三张默认图片缺失已证实。离线 CHG01 相对 FW06 仅多 4 个目录和 3 张图，702 项标签正确，但尚未刷入。不把图片丢失等同于 gr_init 失败。
- 请明确哪种证据可区分“绘制器初始化失败造成电量显示状态未更新”和“没有收到第一份电池回调”。如果按键由固件处理、没有日志或 boot_min_cap_ 未知，禁止把外部表现当作唯一证据。后续必须有人值守，不能自动关机。
