以下为基于你提供事实的独立离线交叉复核结论，全程不涉及任何刷机命令或设备操作授权。

1）#09 离线充电 UI 与 CHG02 隔离候选
①裁定： 需补证（资源结构方向正确，但打包校验链与根因定位证据未闭环，暂不建议直接送审上机）

②最强支持证据与反例：

支持证据： AOSP 17 healthd_mode_charger 缺 animation.txt 时确实原生回退到 BASE_ANIMATION 与 InitDefaultAnimationFrames（6 帧），资源路径 /vendor/etc/res/images/default/charger/ 与 vendor_configs_file 标签、目录/文件属主权限均符合 AOSP charger_res_images_vendor 规范；703 vs 696 条目零回归。

反例与风险点：

fbcon 解释过度： DRM_FBDEV_EMULATION=y + FRAMEBUFFER_CONSOLE=y + VT_CONSOLE=y 只能解释“为什么左上角会出现闪烁光标”，不能解释为什么关机后背光未灭、系统未掉电。正常关机路径会在 device_shutdown 阶段关闭背光并由 PMIC 断电；若背光常亮且有光标，存在两种完全不同的可能——原内核关机卡死未断电，或因插线触发进入了 charger 模式但 vendor.charger 未成功接管 DRM/VT。

离线重打与 AVB/布局差异： control.img 与 PNO01 字节哈希不同（aee46bcd… vs a3e011a7…），说明离线 mkfs.erofs 的元信息/布局与 Soong 产物不一致。若设备 vendor_a 启用了 AVB/dm-verity 或对镜像尺寸/块对齐有硬校验，脱离 Soong/avbtool 重打的镜像可能无法挂载或破坏校验链。

PNG 帧格式未核验： AOSP minui 对 battery_scale.png 的 6 帧解析依赖特定交错/分帧格式（res_create_multi_display_surface），仅核对文件名和 SHA256 不能保证其与当前 AOSP 17 minui 及本机屏幕 DPI/分辨率匹配。

③缺失的决定性证据：

历史“关机背光未灭+光标”同轮的 ro.bootmode、PMIC reset reason、VBUS/插线状态、关机末期内核日志。

vendor_a 当前的 AVB/dm-verity 校验状态与分区大小限制。

battery_scale.png 的实际像素尺寸、颜色类型与交错帧结构核验结果。

④下一项最小单变量验证与通过/失败判据：

最小只读判据（区分四类状态，不改关机/充电逻辑）：

原内核未关完： ro.bootmode 仍为正常启动值，uptime 未重置，日志停在 reboot: Power down / device_shutdown 之前，无新一次内核启动头。

进 charger 但服务失败： ro.bootmode=charger，内核已重启，但 init.svc.vendor.charger 为 stopped/restarting，且 dmesg/kmsg 存在服务退出码、缺库或 AVC 拒绝。

无首回调： vendor.charger 存活且显示初始化成功，但无 OnHealthInfoChanged 回调日志（Health HAL 未起或 Binder 超时），导致 have_battery_state_=false、拔线 10 秒倒计时不触发。

纯绘制失败： vendor.charger 存活且已收到首回调，但日志报 Cannot load image、res_create_multi_display_surface 失败或 gr_init/DRM atomic commit 失败。

CHG02 上机前判据： 需先确认上述四类状态属于“纯绘制失败（缺资源）”，且补齐 AVB/尺寸校验与 PNG 帧格式核验；上机后通过判据为 ro.bootmode=charger 下正常显示 6 帧充电动画且拔线 10 秒自动关机，失败判据为黑屏/光标/服务崩溃或拔线不关机。

⑤最小原生修改位置或暂缓理由： 暂缓上机。若确认仅缺资源，长期应通过产品 makefile 将 charger_res_images_vendor 纳入正式 Soong 构建而非手工 mkfs.erofs 重打。

2）#07 电源键偶发无法唤醒离线审计
①裁定： 可保留（同意不与 #06 并案，同意不做猜测性 PMIC/输入修改）

②最强支持证据与反例：

支持证据： 快照中 pm8941_pwrkey IRQ 计数为 0，但缺失“故障窗内确实发生物理短按”的同步时间戳记录，且同窗混杂了 activityTimeoutWM=10000 和 deviceId=-1 软件注入的 SLEEP/WAKEUP，完全无法排除“未真按下”或“软件超时/注入混淆”。

驱动审计与潜在真实缺陷：

regmap_read 失败静默返回 IRQ_HANDLED（真实隐患）： 在高通 SPMI 架构下，pm8941_pwrkey_irq 是 IRQF_ONESHOT 线程化中断；若系统刚从休眠唤醒、SPMI 总线尚未完全 resume 时中断线程提前执行，regmap_read(PON_RT_STS) 可能失败并被静默吞掉，导致该次按键彻底丢失且无任何日志。

软件 debounce 窗口： 若休眠前刚按过电源键，唤醒瞬间 ktime_before 命中软件去抖窗口也会静默丢弃事件。

AVC denied getattr（permissive=1）： 当前处于 permissive 模式，不会阻断任何行为；即便在 enforcing 模式下，InputReader 读 wakeup0/event_count 属于统计/唤醒归因观测路径，不影响硬件中断到 KEY_POWER 再到 PowerManagerService 的唤醒主链，应归类为观测权限/策略卫生问题，而非唤醒失败根因。

③缺失的决定性证据：

故障窗内“物理短按电源键 1 次”的精确外部时间戳，与同窗前后的 /proc/interrupts（pm8941_pwrkey）、getevent -lt /dev/input/event0、/sys/.../power/wakeup 开关状态及 wakeup0/event_count 差值。

④下一项最小单变量验证与通过/失败判据：

最小现场采集点（单次物理短按前后对比）： 1) /proc/interrupts 中 pm8941_pwrkey 计数；2) getevent -lt /dev/input/event0 是否上报 EV_KEY KEY_POWER DOWN/UP；3) dmesg 中 PM: suspend exit 唤醒源及是否有 SPMI/PON 错误；4) dumpsys power 中 mWakefulness 与 Last Wakeup 原因。

判据： 若物理短按后 IRQ 计数+0 → 查硬件/PON/wakeup 配置；IRQ 计数+1 但无 event0 上报 → 高度怀疑 regmap_read 静默失败或软件 debounce 丢弃；有 event0 上报但未亮屏 → 查 Android InputReader/PowerManagerService/显示链路。

⑤最小原生修改位置或暂缓理由： 暂缓修改代码。仅在现场证实“IRQ 计数增加但无 KEY_POWER 上报”后，才在 pm8941-pwrkey.c 的 regmap_read 失败分支补 dev_err_ratelimited 诊断日志。

3）#36 DP 训练失败回滚隔离补丁
①裁定： 需修改（存在明确的时钟/OPP 计数泄漏与 DRM 生命周期双重关闭风险，不可直接上机）

②最强支持证据与反例：

支持证据： dp_ctrl.c 原本忽略 phy_configure/phy_power_on/core_clk_enable/link_retrain 返回值，确实会导致训练失败后继续写 SEND_VIDEO 并拖垮后续显示链路。

反例与高危缺陷：

Hunk c（on_stream 调用 deinitialize_mainlink）的生命周期越界与双重关钟风险： 在 DRM/KMS 中，bridge->atomic_enable() 返回值为 void。即使 dp_ctrl_on_stream() 返回错误，DRM 框架仍可能认为该 bridge/CRTC 已处于 enabled 状态，后续拔坞或关屏时会继续调用 dp_display_disable() → dp_ctrl_off()。如果 on_stream 失败时直接调 deinitialize_mainlink() 关掉了 mainlink/link clock 和 PHY，却没有同步清除对应的状态标记或与上层 dp_display 状态对齐，后续 dp_ctrl_off() 会触发二次关钟（clk_disable 下溢 WARN）和二次 phy_power_off。

Hunk a（enable_mainlink_clocks）部分失败泄漏： 若函数内先开了时钟或设了 OPP，再调 phy_configure/phy_power_on，失败时直接 return 会导致前面已开启的时钟/OPP 计数泄漏。

多变量耦合： 三个 hunk 跨越了 enable_mainlink_clocks、on_link、on_stream 三个不同阶段，且 on_stream 越权回滚了 on_link 建立的资源，不符合最小单变量原则。

③缺失的决定性证据：

dp_ctrl_on_stream() 失败返回后，调用链 dp_display_enable() → msm_dp_bridge_atomic_enable() 以及后续 dp_display_disable() 的完整状态机与 clk/phy 引用计数追踪。

enable_mainlink_clocks() 内部在 phy_configure/phy_power_on 之前的完整资源申请顺序。

④下一项最小单变量验证与通过/失败判据：

静态复核先于上机： 逐行核对 dp_ctrl_enable_mainlink_clocks 的错误跳转标签（goto err 逆序释放），并确认 dp_ctrl_on_stream 失败时应只回滚 stream 级资源（清 pattern、不写 SEND_VIDEO、关 pixel clk），把 mainlink/PHY 释放留给 on_link 失败路径或统一的 dp_ctrl_off()，避免跨层双重释放。

通过/失败判据（未来上机）： 通过 = 训练失败时不再写 SEND_VIDEO、DSI 不花屏、拔坞后无 clk_disable underflow / phy_power_off 告警且下次插坞可正常恢复；失败 = 出现任何时钟/OPP/PHY 计数告警或死锁。

⑤最小原生修改位置或暂缓理由： 需先修改 drivers/gpu/drm/msm/dp/dp_ctrl.c 补丁：拆分或修正回滚边界，确保每个函数只回滚自己申请的资源，并与 dp_display.c 的 disable 路径保持对称；deinitialize_mainlink 和 host_phy_init 另立独立单变量候选。

4）#03 DWC3 ep0out -110 隔离诊断补丁
①裁定： 可保留（作为纯诊断补丁方向正确，但上机前需做一处静态清理检查）

②最强支持证据与反例：

支持证据： 现有日志只报 failed to enable ep0out，无法区分是 DEPSTARTCFG、DEPCFG 还是 DEPXFERCFG 返回 -110（-ETIMEDOUT）。在慢路径（ep0 enable）加子步骤与 ret 打印不会改变正常执行流。

反例与注意点：

与旧 03 补丁的叠加边界： 本补丁叠加在“旧 03 补丁（soft_connect 检查 __dwc3_gadget_start 失败后不执行 run_stop(true)）”之上。需静态核对 soft_connect 在调用 __dwc3_gadget_start 之前是否已注册了 IRQ；若已注册 IRQ 且 __dwc3_gadget_start 失败后直接返回而未 free_irq，会导致 UDC 重绑时出现 IRQ 泄漏或重复注册。

ep0in 失败清理： 需确认 __dwc3_gadget_start 中 ep0in 启用失败时是否正确逆序禁用了 ep0out（上游标准路径有 err1 清理标签，需核对未被破坏）。

core.c 未检查 soft_reset 返回值： 现场无 soft reset failed 日志，且属于另一处行为修改，必须单列候选，不要混入本诊断补丁。

③缺失的决定性证据：

ep0out 启用失败时究竟是哪一条 DEPCMD 超时，以及同刻 DWC3 控制器时钟、QMP PHY 模式/电源状态（GUSB2PHYCFG、GUSB3PIPECTL、DCTL）。

④下一项最小单变量验证与通过/失败判据：

现场应采点： 本补丁输出的 start_config/set_ep_config/set_xfer_resource 具体失败步与 ret；同刻 dwc3 角色状态（mode/current_dr_role）与 QMP PHY 状态。

区分判据：

DEPSTARTCFG 即返回 -110： 高度指向 DWC3 核心时钟/PHY 时钟未就绪或控制器未退出复位/挂起态（而非端点参数问题）。

DEPSTARTCFG 成功、DEPCFG 返回 -110： 指向端点状态机卡死或 PHY 在命令中途掉电/挂起。

前两者成功、DEPXFERCFG 返回 -110： 指向传输资源分配状态异常。

⑤最小原生修改位置或暂缓理由： 静态确认 soft_connect 失败路径无 IRQ 泄漏后可保留用于现场采样；core.c 的 soft_reset 返回值检查另立单变量候选，暂不合入。

5）#10 SMB1396 禁用时跳过寄存器写入隔离增量补丁
①裁定： 需修改（存在并发竞态与部分初始化失败后跳过停泵的安全缺口；强烈同意继续保持电荷泵禁用）

②最强支持证据与反例：

支持证据： 在 enable=0 且无电芯/瞬时保护规格的前提下，避免驱动无意义地访问硬件寄存器是正确的防御方向。

反例与高危缺陷：

部分初始化失败导致“跳过停泵”的安全漏洞（最严重）： 若 smb_hw_init() 执行到一半（例如已写入部分控制寄存器）才失败，函数返回错误且 hw_initialized 保持 false。随后 remove/shutdown 看到 hw_initialized == false 就会跳过停泵确认，导致硬件残留半初始化状态。

enable 动态切换与 smb_poll_work 的并发竞态： 若 sysfs 修改 enable 与 smb_poll_work、remove/shutdown 未共享同一把 mutex（且 remove/shutdown 未先 cancel_delayed_work_sync 再检查状态），可能出现 poll_work 正在执行 smb_hw_init 时 enable 被置 false 或进入 shutdown，导致 hw_initialized 状态错乱。

硬件默认态假设未证： enable=false 时完全跳过寄存器读写，隐含假设“硬件复位/bootloader 后 SMB1396 必然处于物理关闭态”。在 enable 永远为 0 的隔离态下，若从未有人启泵则风险低；但在未来受控启用路径下，热重启可能遗留硬件状态。

③缺失的决定性证据：

电芯规格、MM8013 滤波窗口、独立 IBUS/瞬时电压与硬件保护动作时延（已明确缺证，继续禁止启泵实充）。

enable sysfs 节点、smb_poll_work 与 remove/shutdown 的完整锁域覆盖情况。

④下一项最小单变量验证与通过/失败判据：

主机夹具补充单测（修改后）： 1) 注入 smb_hw_init 中途失败，验证驱动立即执行内部安全回滚/停泵，且 remove/shutdown 不会跳过停泵确认；2) 模拟 enable sysfs 与 poll_work/shutdown 并发，验证无竞态、无悬空初始化。

通过/失败判据： 任何初始化失败路径均触发确定性安全停泵且无并发竞争为通过；出现半初始化残留或跳过停泵为失败。

⑤最小原生修改位置或暂缓理由： 需修改 pps-skip-hw-when-disabled.patch：

将 bool hw_initialized 改为三态枚举（HW_UNINIT / HW_INIT_FAILED / HW_READY），smb_hw_init 内部任何失败必须立即尝试安全停泵回滚，且 remove/shutdown 仅在 HW_UNINIT 时跳过，只要曾触碰过硬件（HW_INIT_FAILED 或 HW_READY）就必须执行停泵确认。

用同一把 mutex 保护 enable 与状态机，并在 remove/shutdown 中先 cancel_delayed_work_sync 再加锁停泵。

在 enable 永远为 0 的当前阶段，修改完上述安全不变量即可保持禁用；未来受控启用前仍必须补齐电芯与硬件保护规格。

6）#01 LPM02 隔离启动候选
①裁定： 可保留（建议暂缓上机，待 #03 现场诊断完成后再定）

②最强支持证据与反例：

支持证据： 在 ACK 6.18.65 DWC3 中，snps,usb2-gadget-lpm-disable; 精准作用于 gadget（设备）模式，关闭 USB2 LPM（L1 链路电源管理）能力通告与硬件 L1 转换；不影响主机模式、不影响 PD/BC1.2 充电、不改变系统唤醒路径，仅在设备模式连接主机空闲时略增极小 USB2 链路功耗。DTB diff 严格 +1/-0，是干净的可证伪单变量对照。

反例： 历史大文件停传发生在早期 SS03+UG01 基线，且现有证据并未证明根因是 USB2 LPM；当前更靠前的阻塞点是 #03（ep0out -110）。

③缺失的决定性证据：

在当前 QMP01 基线上，历史“接收队列回填但中断停滞”是否仍可复现，以及复现时是否确实触发了 USB2 L1 挂起/恢复异常。

④下一项最小单变量验证与通过/失败判据：

对照方式： 仅在 #03 诊断明确且当前基线稳定复现 USB2 传输停滞后，以 boot_qmp01.img（对照组）vs boot-lpm02.img（实验组）做同条件大文件双向传输对照。

通过/失败判据： 通过 = 实验组连续多轮大文件传输无中断停滞且无 ep0/UDC 错误，对照组复现停滞；失败 = 实验组仍停滞或出现新的 USB2 枚举/断连回归。

回退/停止条件： 若出现无法枚举、ADB 断连或 #03 恶化，立即停止对照并回退 QMP01。

⑤最小原生修改位置或暂缓理由： 候选本身无需修改，但建议在拿到 #03 现场诊断前暂缓上机，避免将 UDC 启用失败与 USB2 L1 停传混为一谈。

7）其他离线审计结论复核
a) #43（pstore/持久日志）：

①裁定： 可保留

②核验结论： 未过度推断。ramoops 在受控重启后为空，通常意味着 bootloader/TZ 在复位时清空或未保留该段 DRAM；在不开 PSTORE_PMSG/PSTORE_BLK、不借用未知分区、不改 DT 写未知地址的约束下，没有遗漏其他免改合法的跨重启持久日志通道（高通 minidump/ramdump 依赖 bootloader 开启且非常规日志通道）。后续走主机侧实时转发 + 重启后只读采集是唯一合规路径。

b) #APEX（apexd-bootstrap）：

①裁定： 可保留

②核验结论： 准确。reboot_on_failure reboot,bootloader,bootstrap-apexd-failed 将 OnBootstrap 的三类失败折叠为同一个 bootreason 字符串，无失败当次启动日志既无法定子因，也不能等同于首次复位源。当前只能补实时留证，不应改系统/APEX/init。

c) #HALL（霍尔传感器）：

①裁定： 可保留

②核验结论： 方向合理且原生。bu52053nvx 挂在 SLPI egpio 且由闭源 sensors.qti/sensors.ssc 管理，AP 侧无法直接 claim，改闭源 SLPI 既不可行也无必要。在 vendor 层用源码构建轻量 Sensors HAL 客户端 → uinput 注入标准 EV_SW/SW_LID 交给 Android 原生 LidBehavior，是当前约束下最干净的原生解；等 #04/#36 稳定后再无坞验证极性与抖动完全合理。

d) #05/#02/#06（异常重启/拔坞 Hub/USB 供电）：

①裁定： 可保留

②核验结论： 同意暂缓。缺少同轮 PMIC 原始寄存器、IRQ trace、VBUS/净电流与同步动作时序，任何改码都是盲猜。

特别担心的高风险点
#36（dp_ctrl.c）的跨层回滚与双重关钟风险： on_stream 失败时直接调用 deinitialize_mainlink 极易与 DRM bridge->atomic_disable 后续调用的 dp_ctrl_off 冲突，引发 clk_disable 下溢、OPP 计数错乱甚至内核 panic，且 enable_mainlink_clocks 提前返回可能泄漏时钟。

#10（SMB1396）部分初始化失败跳过停泵与并发竞态： bool hw_initialized 二态模型无法表达“初始化中途失败”，一旦未来受控启用，可能把硬件留在未定义态且绕过 remove/shutdown 的停泵保护。

#09（CHG02）脱离 Soong 重打镜像与根因未分流： 在尚未证明历史“关机背光未灭+光标”确实进入了 charger 模式之前，直接把离线重打的 vendor 镜像送审上机，既可能撞上 AVB/verity 校验，也可能把“内核关机卡死”误判为“缺充电图片”。

建议优先送审项（按风险收益比排序）
第一优先：#03（dwc3-ep0-diagnostic.patch） — 补做一次 soft_connect 失败路径 IRQ 清理的静态核对后即可优先送审。它几乎零行为风险，且能直接解开当前最核心的 USB gadget ep0out -110 黑盒，为后续 #01（LPM02）与带坞问题提供底座证据。

第二优先：#07 离线只读采集方案 — 无需改任何镜像，只需在下次现场窗口按“单次物理短按前后同步采点”执行，即可快速定性是硬件/PON、驱动静默吞错还是上层超时。

修改后再送审：#10（改三态枚举+锁保护）与 #36（修正 dp_ctrl.c 回滚边界与时钟对称性） — 两者都属于有明确根因价值的修复，但必须先消除上述高风险缺陷。

暂缓送审：#09（CHG02）与 #01（LPM02） — #09 需先用只读判据区分“关机未完 vs 进 charger 失败”并核验 AVB/PNG；#01 需等 #03 现场诊断结果出来后再决定是否启动对照。







Gemini 是一款 AI 工具，其回答未必正确无误。

Analyzing USB link power management and persistent kernel log backends
