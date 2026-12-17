以下为 v2 修正与补证后的独立离线复审结论，全程不涉及刷机命令或设备操作授权。

1）#10 SMB1396 skip-hw v2
裁定： 可保留（安全不变量已闭合，仅需确认一处重试策略细节；继续维持 enable=0 禁用）

核心复审结论：

半初始化与停泵不变量： 三态 enum smb_hw_state（UNINIT / INIT_FAILED / READY）+ smb_hw_init 失败立即执行 smb_hw_rollback() + remove/shutdown 对非 UNINIT 均执行最多 3 次停泵，已彻底堵住上一轮“半初始化后跳过停泵”的安全漏洞。

锁序与并发安全性： module_param_cb 与 smb_poll_work 共用 enable_lock（且 enable_lock 始终在 chip->lock 外层），remove/shutdown 先无锁调用 cancel_delayed_work_sync() 再取 chip->lock，无 ABBA 死锁风险。

smb_hw_rollback 是否足够： 仅调用 smb_confirm_switcher_off()（写 EN_SWITCHER=0 并读回确认）满足核心安全不变量（确保电荷泵物理关闭）。前提是 smb_hw_init_locked() 内部没有关闭硬件级保护或开启不可逆的外部供电路径。

仍需核对的细节与夹具缺口：

INIT_FAILED 后的轮询行为（需静态核对）： 若未来 enable=true 且 hw_state == SMB_HW_INIT_FAILED，下一次 smb_poll_work 触发时是锁存失败态（等待 enable 翻 0 再翻 1 才重试），还是每个轮询周期无限重试 smb_hw_init()？若是后者，I2C 故障时会导致持续写寄存器与日志刷屏，建议锁存 INIT_FAILED 直到显式禁用再启用。

主机夹具缺口： 单线程夹具无法覆盖真实内核 SMP 并发（例如 CPU0 写 sysfs enable 与 CPU1 执行 smb_poll_work 或 remove() 的真实抢占窗口），未来若进入受控启用阶段需在内核态开启 LOCKDEP 验证。

当前阶段建议： 维持 enable=0 禁用不变；确认上述 INIT_FAILED 非无限重试后可保留。

2）#36 DP ctrl v2
裁定： 可保留（回滚边界与 DRM 生命周期已对齐，消除双重关钟风险）

核心复审结论：

与 DRM bridge/atomic_disable 生命周期对称性： msm_dp_ctrl_on_stream() 删除了 deinitialize_mainlink() 与 dev_pm_opp_set_rate(0)，失败时仅清 training pattern、按 stream_clks_on 关 pixel_clk 并清标志、不写 SEND_VIDEO。这样 on_stream 只回滚 stream 级资源，link/mainlink/OPP/PHY 统一交由 on_link 失败路径或后续 dp_display_disable() → msm_dp_ctrl_off() 释放，已完全消除双重 clk_disable 下溢与二次 phy_power_off 风险。

enable_mainlink_clocks 只调 phy_power_off 不调 phy_exit/init： 正确。phy_init 属于上层 host_phy_init / link 初始化生命周期，不属于 enable_mainlink_clocks 申请的资源，这里只做 phy_power_off 是严格对称的。

on_stream 失败后保留 link clock/mainlink 是否会导致状态不一致： 不会。DRM atomic KMS 保证 atomic_enable 之后必然配对一次 atomic_disable（触发 msm_dp_ctrl_off()）才会进入下一次 enable；且 stream_clks_on 已清零，后续 off() 不会重复关 pixel_clk。

仍需注意： 无需再拆分；上机验证时重点观察训练失败后拔坞再重插的 clk/OPP/phy 计数是否干净（无 WARN_ON）。

3）#09 PNG/AVB 静态补证
裁定： 产物静态门禁已通过，但问题本身仍“需补证”（CHG02 镜像本身合规，但不能据此定论历史“关机背光未灭+光标”就是缺资源导致）

核心复审结论：

PNG 与 AVB 静态门禁： 已补足。battery_scale.png 含 tEXt Frames=6（120×1116，186px/帧）与 InitDefaultAnimationFrames 6 帧严格匹配；同机历史日志确认 VerificationDisabled 且 AVB HASHTREE disabled on /vendor，镜像体积远低于分区上限。仅就“向 PNO01 补齐原生充电图片资源”而言，CHG02 候选已无静态硬伤。

不可过度推断的点： 补齐静态门禁 ≠ 证明历史故障根因是缺图片。在拿到历史“关机背光未灭+光标”的同轮日志前，仍不能排除原内核关机卡死未断电或 vendor.charger 服务启动失败。

根因分流仍缺的最小只读字段（下次现场采集）：

ro.bootmode（确认是否真进入了 charger 模式）

init.svc.vendor.charger 与 dmesg/kmsg 中 charger 服务退出码/AVC（区分服务崩溃 vs 存活）

关机末期内核日志尾行与 PMIC reset reason（区分原内核关机卡死 vs 正常重启进 charger）

VBUS/插线状态与 OnHealthInfoChanged 首回调记录（区分无首回调 vs 纯绘制失败）

4）#03 DWC3 ep0out -110 静态核对
裁定： 可保留（确认为当前现场首选的零行为风险诊断候选）

核心复审结论：

gadget_bind_driver() 在 pullup → dwc3_gadget_soft_connect() 失败时确实会走 err_connect_control → synchronize_irq → usb_gadget_udc_stop_locked → dwc3_gadget_stop → free_irq，因此早返回不会造成 IRQ 泄漏或重复注册。

__dwc3_gadget_start() 中 ep0in 失败的 err1 逆序清理未被破坏，core.c 的 soft_reset 返回值检查已正确单列，无其他遗漏。

综合排序建议（仅离线评审视角）
可直接保留为就绪候选： #03（第一优先，零风险纯诊断）、#36 v2（对称性已修复）、#10 v2（核对完 INIT_FAILED 不无限重试后保留，继续维持 enable=0）。

产物合规但需先补现场分流证据： #09（CHG02）。







Gemini 是一款 AI 工具，其回答未必正确无误。

Inspecting kernel concurrency and display stream states
