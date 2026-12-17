### 一、最值得推进的 5 个动作

1. **动作 1：#47 横屏下拉手势全链路单次追踪（独立优先，需人在场操作 1 次）**
* **做法**：在正常横屏与外屏断开后各做一次左上/右上短拖，按同一 `downTime`、`displayId` 串联 `InputDispatcher`、`StatusBarRoot` 转发日志、`ShadeTouchLog`、`SceneContainer` 状态（`currentScene`/`transitionState`）及 `dumpsys SurfaceFlinger` 中 `NotificationShade` 的 `displayId/layerStack/visible`。
* **可排除假设**：若 `currentScene` 已切入 Shade 且 `displayId=0`、`layerStack=0`、`visible=true`，则排除手势与场景切换故障，锁定合成/绘制；若未进入 Shade，则排除显示层问题，锁定 `StatusBarRoot.kt` 转发条件或子视图消费。
* **前置条件**：无需外设，仅需机主在场短拖。


2. **动作 2：#02/#04/#03 同版对照采集（UG03 分别配角色包 vs DP 包，需人在场插拔）**
* **做法**：固定同一 UG03、同一扩展坞、同一方向与供电，预插一个纯 USB2 外设（如 U 盘），分别在角色包（无 DP）与 DP 包（有 DP）下记录 `qmp_combo_usb_power_on`、`qmp_combo_typec_mux_set`、`usb1/2 PORTSC`、`xHCI IRQ` 及回插电脑时的 `dwc3` / `configfs` 状态序列。
* **可排除假设**：可一次性证伪“仅 `pipe_clk` 重复关闭导致双 Hub 消失”，切分 USB2 枚举失败与 QMP USB3 PHY 超时的归属，并锁定 #03 反插 `ep0out` 失败是否直接继承自 #04 PHY 异常。
* **前置条件**：需人在场插拔扩展坞与电脑。


3. **动作 3：#43 ramoops 跨重启只读审计（独立任务，无需外设，可先做）**
* **做法**：在一次受控正常重启前后，只读核对 `0x9e400000` 保留区设备树属性、`/sys/fs/pstore` 挂载与用户态消费者（如 `pstore` 读取清理脚本/dropbear/init 触发器），对比重启前后 `console-ramoops` 是否曾生成。
* **可排除假设**：区分“bootloader 清零保留内存”、“用户态读走清理”与“`max_reason=2` 且 `always_kmsg_dump=N` 导致非 Oops 不写 kmsg dump”。这是后续排查 #05、#09 的基础设施。


4. **动作 4：#06/#07 SPMI 中断链路同步采样（需人在场短按电源键与拔插线）**
* **做法**：在同一启动周期内开启 `pmic_arb_chained_irq`、`periph_interrupt`、`pm8941_pwrkey_irq`、`pmic_typec_port_isr`、`tcpm_cc_change`、`tcpm_vbus_change` 跟踪，先记录正常态基线；若再次进入 #06 异常（TOGGLING 且 ADB 在线），立即在场短按一次电源键。
* **可排除假设**：直接判定 #06 与 #07 是否共源于 SPMI/PDC 父中断卡死，还是 Type-C 子中断去抖与按键无实按的独立事件。


5. **动作 5：#01 新版（DP + UG03）同条件 OUT/IN 对照（独立任务，仅需电脑直连）**
* **做法**：固定线材、端口与 109772800 B 临时内存载荷，在新版分别测亮屏/熄屏 OUT 与 IN，同步抓取主机 UCX 完成量、板端 DWC3 TRB 所有权、IRQ 计数与 USB2 LPM 状态。
* **可排除假设**：确认 #01 在当前 DP + UG03 基线是否仍复现；若复现，切分是 DWC3 EP1 OUT 中断丢失、LPM 退出阻塞还是 FunctionFS 回填停滞。



---

### 二、44 项逐题复核表

> 证据强度标注：`实测支持` / `源码支持` / `仅推断` / `缺证`。

| 编号 | 裁定（证据强度） | 最强证据与反例 | 缺失的决定性证据 | 下一项最小单变量验证及正反判据 | 最小原生修复位置或暂缓理由 |
| --- | --- | --- | --- | --- | --- |
| 01 | 待新版复核；倾向 DWC3 EP1 OUT/中断或 LPM 停滞（实测支持） | **证**：18.9MB 停传时有线 shell 停、无线正常（排除 UFS）；DWC3 IRQ 停在 3981，8 项 TRB 硬件持有，设备完成领先主机 7–8×16KB。<br>

<br>**反例**：估算队列归零 17 次中 15 次恢复，成功空窗（1707µs）长于故障首项回填（227/923µs），证伪单纯队列归零致停。 | DP + UG03 同条件熄屏 OUT 复现数据；停传瞬间的 LPM 链路状态与 DWC3 事件缓冲区指针。 | 固定线/口/载荷测 DP+UG03 亮/熄屏 OUT 与 IN。**正**：熄屏再停且 TRB 硬件持有+IRQ 停涨；**反**：多轮 1GiB 双向哈希通过则收口。 | 暂缓改代码；若复现，定位 `drivers/usb/dwc3/gadget.c` EP1 OUT 事件/LPM 退出路径。 |
| 02 | 实机故障；USB2 与 USB3 需拆因（实测支持） | **证**：角色包见 1-1/2-1 双 Hub；DP+UG03 出图但仅剩根 Hub，且 `port01` 现 `Connected Disabled Link:Polling CSC`。仅拔 HDMI 留 PD 仍无下游 Hub。<br>

<br>**反例**：角色包 480/10000 Mb/s 均正常，排除硬件彻底损坏。 | 同 UG03 下角色包 vs DP 包接入纯 USB2 外设的 PORTSC/xHCI 枚举日志；PS5169 实际供电依据。 | 同 UG03+同坞预插 USB2 外设对比角色包与 DP 包。**正**：DP 包在 `pipe_clk` 告警前即无 USB2 枚举；**反**：换坞或预插外设可用则收窄为坞切换特性。 | 排查 `phy-qcom-qmp-combo.c`、PS5169/FSA4480 mux 顺序与 `dwc3` 角色切换协同。 |
| 03 | 实机故障；第二层为 UDC 绑定后 `ep0out` 启动失败（实测支持+源码支持） | **证**：UG03 反插回电脑报 `dwc3: failed to enable ep0out`，`UDC=a600000.usb` 但 `state=not attached`；一次标准 Gadget 重置恢复。<br>

<br>**反例**：正插全程自动恢复；UG03 已解决第一层 EBUSY 不重协调。 | 本地 `dwc3` 中 `__dwc3_gadget_start()` 错误返回值是否被上层吞掉的源码核对；反插瞬间与 #04 PHY 超时的精确时序。 | 反插回电脑按单次连接记录 `udc/core.c` bind、`__dwc3_gadget_start` 返回值、ep0 使能与 `UsbGadget` 事件。**正**：错误未回传致 UDC 残留；**反**：先于 bind 已 PHY 失败则归因 #04。 | `drivers/usb/dwc3/gadget.c` 错误传播与 `usb/gadget/UsbGadget.cpp` 状态机对齐（依赖 #04 先清）。 |
| 04 | 确认驱动缺陷；首次 PHYSTATUS 超时 + 失败路径时钟/计数失衡（实测支持+源码支持） | **证**：`612.695s` 等 3 次 `phy initialization timed-out`，随后 3 组 `pipe_clk already disabled/unprepared`；实装 `ko` 与本地产物同 SHA-256。源码见 `mux_set` 未查 `power_on` 返回却 `usb_init_count++`。<br>

<br>**反例**：无（超时与重复关钟均已实测复现）。 | 首次 `PHYSTATUS` 超时的硬件前置条件（公共 PHY/电源/时钟状态）；`qmp_combo_com_init(force=true)` 完整错误路径核对。 | 在 D 模式、换向、断开路径追踪 `usb_init_count`、`pipe_clk` 启用计数与 `PHYSTATUS` 寄存器。**正**：`power_on` 失败后 `usb_init_count` 仍递增致重复关钟；**反**：计数守恒但仍超时则查供电/时钟源。 | `drivers/phy/qualcomm/phy-qcom-qmp-combo.c`（先修 `PHYSTATUS` 超时根因，再修 `mux_set` 返回值检查与计数守恒）。 |
| 05 | 证据不足；仅复现 1 次且无崩溃现场（缺证） | **证**：首次外屏切回时 uptime 归零、`system_server` PID 变、`bootreason=reboot`、pstore 空。<br>

<br>**反例**：后两次先拔 HDMI 再回电脑未重启；#04 时钟告警在不重启时同样出现，不能单凭告警定因。 | 故障当轮的末期内核日志（受阻于 #43）；当轮精确动作是拔坞还是插电脑。 | 须先解 #43；之后在场分步测试拔 HDMI -> 拔坞 -> 插电脑，同步跟踪 HPD/Type-C/VBUS/`kernel_restart`。**正**：复现并抓到复位源；**反**：多轮无异常则降级观察。 | 暂缓修改，先补 #43 日志通道与 #04 驱动稳定性。 |
| 06 | 实机故障；Type-C 状态机脱节而 USB2 数据独立在线（实测支持） | **证**：异常启动 TCPM 卡 `TOGGLING`、`partner` 空、`pm8150b-usb-observed/online=0`，重插不恢复，但 ADB `configured`。<br>

<br>**反例**：同包重启后 7.269s 正常 `SNK_READY`。 | 异常窗口内父中断 `pmic_arb_chained_irq` 与 Type-C 子中断（CC/VBUS/attach）实时增量对比。 | 异常复现时动态按名采样父/子 IRQ、`tcpm_cc_change`、`tcpm_vbus_change` 与 APSD。**正**：子 IRQ 涨而 TCPM 无响应查去抖；子 IRQ 不涨查 PMIC arb/PDC；**反**：均正常查 Health 观察层。 | 待定位后修 `qcom_pmic_typec_port.c` 去抖/IRQ 或 SPMI PMIC 中断路径。 |
| 07 | 证据不足；暂不能与 #06 并案（缺证） | **证**：异常窗口 `KEY_POWER` 已注册且 `wakeup enabled`，`pm8941_pwrkey_irq` 计数 0。<br>

<br>**反例**：无同时段“确实按下电源键”的实证；同窗有 `activityTimeoutWM=10000`；重启后按键正常（IRQ 增至 6）。 | 异常发生时在场短按电源键的同步记录（父 IRQ -> `pm8941_pwrkey_irq` -> `event0` -> `PowerManager` -> DSI/背光）。 | 仅在场短按 1 次同步采集全链路。**正**：按压后 `pm8941_pwrkey_irq` 仍为 0 则坐实硬件/SPMI 中断丢失；**反**：`event0` 有上报则转查 PowerManager/DSI。 | 暂缓修改，等在场复现采样。 |
| 08 | 局部通过；四子项分属不同根因（实测支持） | **证**：08a 改 `CLOCK_BOOTTIME` 后 10/10 扫描可见；WR01 亮屏 90/90、熄屏 45/45 ACK。<br>

<br>**反例**：08a 缺同 AP 时钟反例闭环；08c 未验真 RDDM 恢复；08d 缺运行时 `sched_scan`/PNO。 | 08b AP 侧抓包；08c 真 RDDM 下的锁与生命周期追踪；08d 真实拔线深睡后自动找回记录。 | 见第三部分 08a–08d 专项验证矩阵。 | 08a 已原生修；08c 核对 `ath11k` `reconfigure_on_crash` 清理与锁；08d 暂缓（不回退 qcacld，不盲加保活）。 |
| 09 | 历史复现；新包 CHG01 未实机验证（仅推断+源码支持） | **证**：旧 Vendor 缺 3 张 charger 默认图，曾现关机后背光未灭+闪烁光标。源码见 `healthd_mode_charger.cpp` 在 `have_battery_state_=false` 或绘制器空时提前返回。<br>

<br>**反例**：长按菜单另案确认可见；CHG01 仅离线核对未刷。 | 故障时末期日志（依赖 #43）以区分“原内核未关完”与“已进 charger 模式但绘制/电池回调失败”。 | 先修 #43；获批后在场对照纯电池关机与插电关机，核对 `bootreason`、charger 进程日志与画面。**正**：进 charger 但缺首份电池回调；**反**：原内核卡关机流程。 | 补齐 CHG01 缺失资源并按实测日志决定是否修 `vendor.charger` / `healthd_mode_charger`。 |
| 10 | 局部通过；存在 APSD FLOAT 误限流，PPS 缺硬件依据须冻结（实测支持+源码支持） | **证**：正插回电脑 `APSD=0x10 (FLOAT)` 被 `tb371fc_smb5_apsd_icl_ma` 设为 `target=1600mA`（AICL 拉回 500mA）；PPS-Feedback04 离线合成滞后模型仍有 80–500mV 过冲。<br>

<br>**反例**：反插 `0x01` 正常 500mA；带电坞固定 PD 12V/1.58A 协商正常。 | MM8013 真实滤波窗口、硬件独立输入限流/OVP/OTP 响应时延、板级热阻与本机电芯持续/瞬态规格。 | 仅离线审计与既有日志比对：验证 `FLOAT` 归类修正后的 ICL 写回读值；PPS 保持 `enable=0`。**正**：FLOAT 不再抬高至 1600mA；**反**：仍被旧状态沿用则查 `apsd_target_ma` 清理。 | 最小修复：`qcom_pmic_typec_port.c` 中将 `FLOAT` 与 `DCP` 分离；PPS 电荷泵**暂缓启用**直至补齐硬件规格。 |
| 11 | 实机复现；双路径（Display HAL 与 GPU）均存晚呈现（实测支持） | **证**：WR01 两次 6.9%/7.0% 晚呈现（最长连 2 帧）。Display HAL 组提前 5.972ms 建栅栏但晚 6.426ms 发信号；GPU 组提前仅 0.404ms、Binder 耗时 5.850ms。<br>

<br>**反例**：旧 7.016ms `tc_flush` 峰值在 WR01 仅 0.450ms，排除其为主因。 | 逐 token 关联 `dma_fence_wait_start/end`、`msm_atomic_commit_tail`、`dpu_enc_trigger_flush` 与 `drm_vblank_event` 的无损 trace。 | 3 次同姿势预热抓 Perfetto+ftrace，核对 buffer 增量与未闭合切片。**正**：`dma_fence_wait` 阻塞在 commit_tail 前归因 GPU；在后归因 DPU/HWC；**反**：晚呈现率 ≤3% 且无连漏。 | 待切分后定位 HWC 提交排队、DPU latch 或 Mesa/Turnip 渲染管线。 |
| 12 | 主观复现；源码支持接管，缺实测轨迹（源码支持） | **证**：在机 `Launcher3QuickStep.apk` 字节码含 `PagedView` 边缘接管与 `OverScroll.dampedScroll`；算例显示 100px 原始距离映射 11px 可见位移（阻尼感强）。<br>

<br>**反例**：尚无实测手指轨迹证明事件被拦截。 | 真机两端边缘按住/反拖 200px 的逐事件 `DOWN/MOVE/UP`、`mEdgeGlow` 状态与屏幕实际位移对齐。 | 两端边缘分别测按住、反拖 200px 与末段点按。**正**：事件到外层未进 `PagedView` 则为拦截；**反**：已进 `PagedView` 且按阻尼曲线移动则属预期物理模型。 | **暂缓修改** Launcher，未实测复现拦截前不动代码。 |
| 13 | 复现线索；确认掉帧与宽幅跨步，未坐实坐标跳变（实测支持） | **证**：启动设置后两轮 SF 分别 4 晚/9 掉与 3 晚/6 掉，窗口宽 13.89ms 内从 503.67 跳至 1037.74px。<br>

<br>**反例**：两轮在 ~320ms 即触发早退 Home，且图层快照不等同面板呈现。 | 完整无早退的 3 次启动记录，对齐真实 icon drawable、leash、clip、transform 与 present token。 | 关闭高开销图层采样，录 3 次完整启动。**正**：同一帧内 leash 坐标系与 icon drawable 不连续为真跳变；**反**：仅因掉帧导致非线性插值跨步。 | 待定归属（Quickstep / Shell / SF 掉帧）后再定位 `QuickstepTransitionManager`。 |
| 14 | 待验；仅见 CPU7 最高频恢复（缺证） | **证**：CPU7 已见 3187200 kHz 与空闲 844800 kHz。<br>

<br>**反例**：机主反馈跑分阶段卡顿，缺热稳期数据。 | 固定温/电/亮度下的冷启动与热稳期 P50/P95/P99 帧时、CPU/GPU/DDR 频率与功耗曲线。 | 固定场景测冷态与热稳期并降温复测。**正**：热稳期降频伴随 P99 飙升为热限；**反**：冷态即卡查调度/IO/内存。 | 暂缓，等基准压测数据。 |
| 15 | 历史复现；与跑分无时间重合（实测支持） | **证**：692.750–692.799s 连续 20 条 `cb=13`（`fsr=0x402`, `iova=0xd00/0xc80`, `cbfrsynra=0xc20/0x820`）。<br>

<br>**反例**：跑分 746s 才开始，至 1668s 无新增，**证伪与跑分卡顿直接因果**。 | `cbfrsynra` 对应的 MDSS Stream ID 映射及 692.75s 瞬间图层切换（FB/plane/pin-unpin/UBWC）记录。 | 复现图层切换并关联 SID、IOVA、plane、FB。**正**：`iova=0xd00` 指向未映射/早释 UBWC 元数据；**反**：不复现则归为历史瞬态。 | 优先查 DRM/MSM `dpu_plane` 图层映射释放与 UBWC 元数据，不改 GPU 全局设置。 |
| 16 | 局部通过；物理 144Hz 正常，缺设置入口核对（实测支持） | **证**：实测有 60/120/144 Hz；A17 设置曾找不到选项。<br>

<br>**反例**：未核实 72Hz 是否存在。 | `DisplayModeDirector` 约束日志、Settings overlay 配置与跨应用/熄屏恢复的 vblank 实测。 | 跨桌面、第三方应用、视频、熄屏恢复读取 `dumpsys display` 策略与实测 vblank。**正**：仅缺 Settings 资源开关；**反**：模式组不兼容导致被过滤。 | 仅修设备 overlay 资源或 `DisplayModeDirector` 真实配置缺陷，不伪造模式。 |
| 17 | 局部通过；Mesa/Turnip 已运行，缺完整边界数据（实测支持） | **证**：主线 DRM/MSM + Mesa，GLES 3.2 / Vulkan 1.3 已识别，Launcher/Jelly 有 Turnip 证据。<br>

<br>**反例**：版本号不能推导游戏全兼容。 | 高价值负载的加载库、Vulkan Profiles/扩展缺失列表与针对性 dEQP/CTS 子集结果。 | 选 2–3 个典型 3D 负载及 dEQP 同步/格式子集测试。**正**：记录具体缺失扩展或渲染错误；**反**：无报错且帧率稳定。 | 暂缓，按具体缺失扩展在 Mesa/Turnip 原生层跟进。 |
| 18 | 待验；历史现 NoSwapUsage 提示（缺证） | **证**：内核已开 `CONFIG_PM_WAKELOCKS=y`；旧 SOC01 有 NoSwapUsage、cgroup 提示。<br>

<br>**反例**：Kconfig 开启不代表运行态激活或休眠良好。 | 当前 DP+UG03 重启后的 `swapon`、zRAM 压缩算法、cgroup/PSI/LMKD 生效状态及真实内存压力/睡醒耗电。 | 只读核查 `/proc/swaps`、cgroup 挂载、LMKD 日志并做轻压测。**正**：zRAM 未启用则查 fstab/init；**反**：正常挂载则查回收阈值。 | 板级 fstab/init 仅修确有消费者的配置，不盲开内核选项。 |
| 19 | 能力缺口；底层与独立进程已通，未接入正式服务（实测支持） | **证**：原生 V4L2 1080p/2160p 60/60 帧回解通过；独立 Codec2 修复 EOS 丢帧后 24/24 通过。<br>

<br>**反例**：未替换正式服务，仍须核旧 HIDL 输入管理依赖。 | 正式 Codec2 服务组件枚举、profile/level XML、输入分配器（GraphicBuffer/HIDL vs AIDL）差异清单。 | 由普通 MediaCodec 客户端调用新服务测 1080p/2160p 开关、EOS、PTS、回解并回归 AVC。**正**：全过可发布；**反**：缺分配器或 AVC 回归则阻断。 | 补齐 `external/v4l2_codec2` 正式服务注册、分配器适配与 XML（禁止只改 XML）。 |
| 20 | 局部通过；缺件已补齐，首次 fatal 根因未闭环（实测支持） | **证**：FW06 已通过 a009abc75 补齐 11 份 Venus 固件（DR01/UG03 哈希通过），新包启动无报错。<br>

<br>**反例**：旧版编码切硬解曾 fatal，临时补件恢复时采集退出码 124；新包未验证真 fatal 后自动重载。 | 编码器析构切硬解时的 V4L2/HFI session、buffer 所有权与资源回收日志。 | 正常转码与重复编解码切换，记录 V4L2/HFI/remoteproc 与首帧。**正**：多轮切换无 fatal；**反**：遇 fatal 立即停机保现场定位析构竞态。 | 固件已就位；若复现 fatal，修 `drivers/media/platform/qcom/venus` session 析构与资源回收。 |
| 21 | 局部通过；4K60 有呈现证据，4K120 未证真屏呈现（实测支持） | **证**：4K60 有图层与 FrameTimeline 证据；4K120 的 7200 帧仅由 `ImageReader` 接收。<br>

<br>**反例**：`ImageReader` 吞吐不等于真屏 120Hz 扫描输出。 | 4K30/60/120 各 ≥60s 真屏播放的素材 PTS、Surface 队列、FrameTimeline present 与热稳期数据。 | 分档播 ≥60s 核对解码输出、播放器丢帧、SF present 与 vblank 节奏。**正**：热稳期无持续丢帧；**反**：切分卡在解码、合成还是刷新率适配。 | 暂缓，先测清真实上限再定优化点。 |
| 22 | 复现线索；疑与应用侧搬运/GC 相关（实测支持） | **证**：独立进程 4K HEVC 第二段出现慢更新和显式 GC；期间创建两次 V4L2 组件。<br>

<br>**反例**：尚无同片纯 Surface 播放对照，不能直接归罪解码器。 | 同授权样片下“纯 Surface 渲染” vs “第三方播放器/跑分”的组件名、GC 停顿与回压对比。 | **推翻解码器背锅对照**：同片用原生 MediaCodec 直出 Surface 播放。**正**：纯 Surface 流畅无 GC 则证伪解码器故障；**反**：同样卡顿则查 V4L2 实例重建/回压。 | 暂缓改解码器，先做纯 Surface 对照。 |
| 23 | 能力缺口；解码与元数据已通，断点在 HWC/显示输出（实测支持） | **证**：非加密 HEVC Main10/P010/BT2020_PQ/静态 HDR10 已通；SF 收到 P010 但 `forceClientComposition=true`，内屏 `hdrOutputType=SDR`、`supportedHdrTypes=[]`。<br>

<br>**反例**：机主称 ZUI 可用 HDR，排除面板完全不支持。 | 内屏 DRM/双 DSI 实际支持位深（8 vs 10 bpc）、HWC `getHdrCapabilities` 声明来源与面板背光/PQ 曲线依据。 | 同片 SDR/HDR 核对 HWC 能力查询、DRM connector 属性、双 DSI 链路位深与亮度。**正**：查出第一处能力截断点；**反**：无硬件 10 bpc/亮度证据则维持 SDR/色调映射。 | 按断点在 HWC/DRM 面板驱动原生补齐能力声明，禁止改属性冒充。 |
| 24 | 待验；清晰流 HDR10 不能外推（缺证） | **证**：仅有清晰流静态 HDR10 测试。<br>

<br>**反例**：无动态元数据（HDR10+）、安全解码器（`.secure`）与受保护显示路径证据。 | 官方 DRM 能力查询（Widevine L1/L3）、动态元数据解析/传递链路与安全内存（TZ/QSEE）路径支持情况。 | 运行只读 DRM 能力查询与授权样片检查。**正**：明确已具备与缺失层；**反**：缺许可或安全硬件路径则明确缺证并停止。 | 暂缓，缺许可/安全路径不做绕过。 |
| 25 | 局部通过；基础出图通，完整拍摄链路未闭环（实测支持） | **证**：S5K4H7 后摄、GT9772 VCM、HI1339 前摄已有预览和有效 JPEG 记录。<br>

<br>**反例**：首开对焦、白平衡、录像未全验。 | 首开 vs 二开对焦收敛、3A（AE/AWB/AF）稳定性、前后切换及录像时间戳/方向数据。 | 在场用授权测试卡测首开/二开、近远对焦、前后切换与短录像。**正**：首开即准且录像时间戳单调；**反**：仅首开失败查 VCM/传感器上电初始化时序。 | 暂缓，按测试卡分层的具体失败点修 Camera Provider / 传感器驱动。 |
| 26 | 实机复现；`-ENODEV` 需先证实物与 DT 匹配（实测支持） | **证**：开机报 `tb371fc-torch-led` 读 `FLASH_TYPE_REG` `-ENODEV`，`leds-qcom-flash` 报 `rc=-19`（均在 `pmic@4:led-controller@d300`）。<br>

<br>**反例**：两条驱动报错不等于重复占用，也可能是板载无该 PMIC 闪光灯模块。 | 拆机/原厂硬件规格确认是否存在 PMIC 闪光灯；DT 中 `pmic@4` SID、基址 `0xd300` 与父 regmap 只读核对。 | 只读核查 DT 节点、PMIC 子类型与驱动探测顺序。**正**：原厂无此器件则属 DT 冗余节点；**反**：有器件则查 SID/基址/供电。 | 若确认无硬件则从板级 DT 移除冗余节点；有硬件再修 DT/驱动，不强写寄存器。 |
| 27 | 能力缺口；当前无合法原生 IFace Provider（实测支持） | **证**：前摄 ID 1 与设置入口有记录（仅离线 idmap2），当前 `IFace` 服务未注册。<br>

<br>**反例**：A16 方案依赖闭源 `libmegface.so` / `SenseProvider`，不可直接移植。 | 合法可分发的生物识别算法引擎及权限授权。 | 仅做架构设计审查（AIDL `IFace` 弱生物识别声明 + 单前摄并发互斥）。**正/反**：无合法引擎即挂起。 | **暂缓/挂起**，保留正常 Goodix 指纹，不伪造 HAL 或强度。 |
| 28 | 待验；仅有内核模块无端到端记录（缺证） | **证**：已交付 `snd-usb-audio`；内置四扬声器正常。<br>

<br>**反例**：内置 WCD938x 正常不能代表 USB-C 外接音频。 | UAC 数字耳机/转接线的枚举、ALSA 节点、AudioPolicy 路由、麦克风与拔出回迁记录。 | 在场低音量接有源/合规 UAC 设备测播放、录音、暂停、拔出回迁。**正**：自动切入并无缝回迁扬声器；**反**：枚举但无声查 AudioPolicy XML。 | 暂缓，先验 UAC 端到端再定 AudioPolicy 配置。 |
| 29 | 局部通过；控制器与底层在，缺外设长稳（实测支持） | **证**：`btlinux`、`hci0` 存在，历史有 ON；最近服务 OFF 但控制器在。<br>

<br>**反例**：主动关闭不等于故障，但未验 A2DP/HID 及 Wi-Fi 并发。 | 获准耳机（A2DP）与键鼠（HID）的配对、待机回连、路由及与 Wi-Fi 并发传输数据。 | 在场用测试外设测配对、播放/输入、待机回连、与 Wi-Fi 并发。**正**：无断连与卡顿；**反**：并发掉线查 BT/Wi-Fi 共存（QCA6390）。 | 暂缓，按外设实测结果定位。 |
| 30 | 局部通过；FAT 公开卷通，exFAT 与睡醒未全验（实测支持） | **证**：SDCC2/`sdhci-msm`/原生 `vold` 识别 58.2GiB 卡的 8GiB FAT 分区，可写且 Windows 可见。<br>

<br>**反例**：FAT 通过不代表 exFAT 已验；剩余容量多半为原卡分区布局。 | 专用 exFAT 测试卡的热插拔、`fsck.exfat`/内核 exFAT 挂载、哈希校验与睡醒后重新发现记录。 | 用专用 exFAT 测试卡测插入、读写哈希、安全卸载、休眠唤醒后重挂载。**正**：哈希一致且睡醒不掉盘；**反**：挂载失败查 `CONFIG_EXFAT_FS` 与 `vold`。 | 暂缓，按专用测试卡结果决定是否补 exFAT 驱动/工具。 |
| 31 | 待验；输入节点在，缺真笔实测（缺证） | **证**：可见 `NVTCapacitivePen`，模块清单含 `CTN730`。<br>

<br>**反例**：节点存在不代表压感、侧键、掌拒与充电可用。 | 真笔交互时的 `getevent` ABS 轴范围、工具类型、旋转对齐、掌拒与磁吸充电状态。 | 在场用测试笔测书写事件类型（不录内容）、压感轴、旋转、掌拒与附件状态。**正**：轴范围与方向正确；**反**：无响应查触控固件模式或 CTN730 驱动。 | 暂缓，等真笔实测；禁止猜写电源配置。 |
| 32 | 待验；历史有补丁，当前未验（缺证） | **证**：曾有 `pogo-detach` 补丁。<br>

<br>**反例**：无当前键盘与触控板插拔实测。 | 键盘连接/分离/重连时的供电、输入节点增删、键位映射、休眠唤醒与无卡键记录。 | 在场连接、分离、重连并按测试键。**正**：节点干净增删、无悬空/持续唤醒；**反**：分离后残存节点或卡键查 POGO 检测中断。 | 暂缓，等真键盘在场验证。 |
| 33 | 待验；本机作主机可达 10Gb/s，直连电脑未协商 SS（实测支持） | **证**：控制器上限 SSP，作主机接坞可达 10Gb/s；直连电脑 Android/Bootloader 均仅 `high-speed`。<br>

<br>**反例**：线材/电脑口未做交叉排除。 | 已在其他设备验证过 USB3 的数据线，同口正反插双端读取的真实速率与吞吐。 | 用已验 USB3 线直连电脑同口正反插，双端读 `current_speed` 与吞吐。**正**：双面协商 SS 则结案（旧线问题）；**反**：仍 HS 则查板端 peripheral 模式下 QMP PHY 配置。 | 暂缓，先做线材/端口交叉测试。 |
| 34 | 局部通过；识别通，缺真实传输与异常清理闭环（实测支持） | **证**：UG01 已显 USB 用途通知，MTP/PTP/仅 ADB 与 Windows 识别通过。<br>

<br>**反例**：未测大文件传输、取消、锁屏及 UG03 新监听是否误恢复已撤销功能。 | 授权自建测试文件的双端哈希、取消/断线/锁屏重连测试及 UG03 事件日志。 | 测授权/拒绝、锁屏、传输中取消/拔线重连与切回原用途，核双端哈希。**正**：无越权暴露且 UG03 不误恢复已撤销 profile；**反**：误恢复则修 UG03 状态守卫。 | 暂缓，若测出 UG03 误恢复则修 `UsbGadget.cpp`。 |
| 35 | 能力缺口；未交付网络共享 profile（实测支持） | **证**：当前 Gadget 仅含 NONE/ADB/MTP/PTP 及其组合，缺 NCM/RNDIS 共享模式；#39 显示 `cdc_ncm`/`cdc_ether` 未打包。<br>

<br>**反例**：历史 Linux NCM 传镜像不等同 Android Tethering 链路。 | Android Tethering、`IUsbGadget` NCM profile、内核 `usb_f_ncm`、Windows 驱动与无 SIM Wi-Fi 上游转发验证。 | 先查 `IUsbGadget` 与内核 `CONFIG_USB_CONFIGFS_F_NCM`，授权后测获址、DNS、转发与关闭清理恢复 ADB。**正**：原生全通；**反**：缺驱动/模块则按需补齐。 | **暂缓（P2）**，需求明确后再原生补齐 `configfs` NCM 与 `UsbGadget` profile。 |
| 36 | 局部通过；2K60 正反插与拔出恢复已通，4K/音频未验（实测支持） | **证**：正反插实显 `2560x1440@60`（HBR2×2、HPD=1、256B EDID）；只拔 HDMI 后 HPD=0、内屏正常。<br>

<br>**反例**：EDID 列 4K 不代表 4K60 已通。 | 4K 模式协商（带宽/lane/时钟）、HDMI 音频路由、休眠唤醒恢复及连续热插拔记录。 | 分别测 4K 模式接受与物理显示、音频路由、休眠恢复。**正**：区分显示器/转接器与板端（Pin D 仅 2 lane HBR2 带宽上限）限制；**反**：恢复异常则联动 #04 排查。 | Pin D 2-lane HBR2 物理带宽受限属硬件规格；恢复与音频按实测原生补齐。 |
| 37 | 局部通过；静态配套齐，缺动态路径闭环（实测支持） | **证**：DP+UG03 共 121 模块 Build ID 匹配、6895 导入通过、VINTF COMPATIBLE。<br>

<br>**反例**：静态一致不防热插拔、延迟探测、休眠或崩溃恢复时的动态依赖缺失（如 #20 旧缺固件）。 | 热插拔、休眠唤醒及异常恢复后驱动绑定、固件可达与消费者重建的四层核查记录。 | 结合 #02/#08/#20/#44 运行态检查模块绑定与固件加载。**正**：异常后均能重建；**反**：暴露动态缺失则补对应模块/固件。 | 持续门禁观察，不单独改代码。 |
| 39 | 待判；42 项中多数为检查器过时假阳性或按需项（源码支持） | **证**：`gate/check.tsv` 42 项 review，无阻断；如 `NR_CPUS=512`/`NUMA=y` 为通用 GKI/ACK 配置特征，不等于性能故障。<br>

<br>**反例**：`PSTORE_PMSG`、`THERMAL_NETLINK`、`DM_SNAPSHOT`、`BT_LE`、`ZRAM_WRITEBACK` 等与当前待验功能直接相关。 | 各关键项在 ACK 6.18.65 中是否已内建/改名及用户态真实消费者核对。 | 优先核查 5 项高价值项（见下表后附注），其余按触发条件归类。**正**：有明确消费者且缺失则补；**反**：无消费者或检查器过时则标假阳性。 | 仅针对有真实消费者与功能缺口的少数 Kconfig/模块增量处理，禁批量抄 defconfig。 |
| 40 | 待验；数量统计不能排除残留或热插拔错选（缺证） | **证**：Vendor 695 条目、VINTF 兼容通过。<br>

<br>**反例**：未核运行态服务提供者、同名库与真实调用者。 | `lshal`/`dumpsys` 服务列表、进程 `/proc/<pid>/maps`、linker namespace 与热插拔后 HAL 调用日志。 | 只读扫描运行态重复服务与旧 HIDL/库引用。**正**：无重复提供者且均为单一原生 AIDL；**反**：发现热插拔错选旧库则精准移除。 | 无实证不删库，先完成运行态只读盘点。 |
| 41 | 已知限制；4 KiB 运行正常，16 KiB 被 26 个闭源 ELF 阻断（实测支持） | **证**：196 个 ARM64 ELF 中 170 个 ≥16KiB，26 个 4KiB 例外（17 SSC、7 QSEE、2 Goodix）。<br>

<br>**反例**：4KiB 内核下这些 ELF 可正常加载，但换 16KiB 页将直接因 `PT_LOAD` 对齐或隐含 `PAGE_SIZE` 失败。 | 26 个例外 ELF 的同进程装载关系及 ABI 调用边界核查。 | 维持逐文件白名单与门禁，只读核查关键服务 ABI。**正**：无新增 4KiB 例外；**反**：新增自研 4KiB ELF 则修复编译对齐。 | **暂缓切 16 KiB**，保持 4 KiB 与白名单门禁，禁改闭源头。 |
| 43 | 实机复现；配置限制导致非 Oops 不落盘，且 console 亦空（实测支持+源码支持） | **证**：`ramoops` 位于 `0x9e400000` (1MiB)，`console_size=512K`、`max_reason=2` (OOPS)、`always_kmsg_dump=N`；异常后 pstore 空、`bootreason=reboot`。<br>

<br>**反例**：受控正常重启曾见 `reboot,shell`。 | 重启跨 bootloader 瞬间 `0x9e400000` 是否被清零，或用户态是否提前消费清理了 `console-ramoops`。 | 受控重启前后只读查 pstore 挂载、消费脚本与 `console-ramoops`。**正**：重启后 `console-ramoops` 在但无 `dmesg` 则属 `max_reason=2` 过滤；**反**：全空则查 bootloader 清零或消费者清理。 | 优先查清保留区清零/消费点；必要时原生调整 `ramoops` 参数（`always_kmsg_dump`/reason 覆盖）与保留区保护。 |
| 44 | 待验；缺长稳与多轮回归矩阵数据（缺证） | **证**：历史不同版本出现过 `bootstrap-apexd-failed`、传输后无响应、Wi-Fi RDDM、拔坞重启。<br>

<br>**反例**：均为单次/短窗且跨版本，不能归为同因。 | 20 次睡醒、20 次旋转、10 次 Wi-Fi 开关及压力后待机的连续 `boot_id`/PID/ANR/tombstone 回归记录。 | 执行标准回归矩阵，每轮校验 `boot_id`、进程连续性、ANR、tombstone 与耗电；遇崩溃/掉线同步抓易失日志并中止。**正**：全轮无中止通过；**反**：按易失日志分流到具体专题。 | 暂缓，先收口 P0 再跑完整长稳矩阵。 |
| 45 | 待验；仅 A 槽标记成功，缺 B 槽与回滚验证（实测支持） | **证**：高通 GPT 后端 AIDL Boot Control 多次读到 A 槽 `successful=yes, retry=6`。<br>

<br>**反例**：A 槽成功不能外推 B 槽启动、动态分区快照合并或失败回滚。 | 只读前置审查（动态分区表、`update_engine` 配置、`CONFIG_DM_SNAPSHOT`/`DM_VERITY_FEC` 状态）。 | 无独立测试机前停在纸面与只读审查。**正**：确认快照/FEC 依赖齐备；**反**：发现 #39 中 `DM_SNAPSHOT=n` 等前置缺口先补齐。 | **暂缓实机 OTA/切槽**，仅做只读前置审查。 |
| 47 | 实机复现；旧 `onTouch` 告警多半为预期，断点在 Compose 转发或显示归属（实测支持+源码支持） | **证**：`StatusBarEventForwardingModernization` 与 `SceneContainer` 均 enabled，源码明确 `setTouchEventHandler(null)`，`onTouch` 打告警属现代分支预期；坐标系逆映射后左右 `touchableRegion` 均有效；`ShadeTouchLog` 曾见 `SceneContainer` 收到 `DOWN/MOVE/UP` 且 `result=true`。<br>

<br>**反例**：告警与 `ShadeTouchLog` 无同一 `downTime` 关联；`result=true` 不等于面板已展开或可见。 | 同一手势 `downTime` 串联的 `StatusBarRoot.kt` 转发、`SceneContainer` 场景状态与 `NotificationShade` 的 `displayId/layerStack/visible`。 | 正常横屏与外屏断开后各短拖一次，采集上述串联字段。**正**：`currentScene` 切入 Shade 且 `displayId=0/layerStack=0/visible=true` 则查绘制；若未切入则查 `StatusBarRoot` 转发阈值/消费；若 `displayId!=0` 则查外屏断开残留。 | 待定位后在原生 `StatusBarRoot.kt` 或 `NotificationShade` 显示归属管理处修复，禁回退旧处理器或重启 SystemUI。 |

> **#39 最值得优先核查的 5 项及反例**：
> 1. `CONFIG_PSTORE_PMSG`（y/n）：直接关联 #43 用户态末期日志留存；反例：若内核 `console-ramoops` 已被 bootloader 清零，单开 `PMSG` 仍会丢。
> 2. `CONFIG_BT_LE`（y/n）：直接影响 #29 低功耗蓝牙/现代外设；反例：需先核 ACK 6.18.65 中是否已合并或改名，勿凭 `n` 直接判死。
> 3. `CONFIG_DM_SNAPSHOT` / `CONFIG_DM_VERITY_FEC`（y/n）：直接决定 #45 Virtual A/B 快照合并与校验能力；反例：当前未做实机 OTA，不阻断日常启动。
> 4. `CONFIG_THERMAL_NETLINK`（y/n）：关联温控事件通知与 #14 持续性能监控；反例：若用户态 Thermal HAL 走 sysfs 轮询，则属假阳性。
> 5. `CONFIG_ZRAM_WRITEBACK`（y/n）：关联 #18 内存回收策略；反例：若板级未配置回写块设备，开启无收益。
> （其余如 `CONFIG_ANDROID_USB_CONFIGFS_UEVENT/F_ACC`、`NETFILTER_XT_MATCH_QUOTA2` 多属旧 Android 内核检查器过时假阳性；`r8152`/`cdc_ncm`/`uvcvideo` 属按需外设模块，缺模块不构成当前阻塞。）
> 
> 

---

### 三、P0 与核心专题深度交叉检验

#### 1. `#02 / #03 / #04 / #05 / #36`：Type-C / DP / QMP / DWC3 共因边界

* **最早异常与完整因果链**：
1. **首次异常（#04）**：Type-C 完成 `DR_SWAP_CHANGE_DR -> SNK_READY`（`612.666s`）后，仅 29ms 即在 `612.695s` 出现 `qcom-qmp-combo-phy 88e8000.phy: phy initialization timed-out`（`PHYSTATUS` 轮询超时）。此时 `qmp_combo_usb_power_on()` 走错误分支已执行 `clk_disable_unprepare(pipe_clk)`。
2. **恢复/状态失衡（#04 续）**：`qmp_combo_typec_mux_set()` 在 `USB3DP/USB3_ONLY` 分支调用 `qmp_combo_usb_power_on()` **未检查返回值**，仍将 `qmp->usb_init_count++`；且 `qmp_combo_com_init(force=true)` 入口不增 `init_count`、错误尾却可能递减。结果在后续切模式或退出时（`735.072s`、`825.942s`、`995.322s`）触发 `gcc_usb3_prim_phy_pipe_clk already disabled/unprepared`。
3. **向 #03 传导**：反插回电脑时，PHY 处于上述失衡/未就绪状态，DWC3 切回 peripheral 执行 `__dwc3_gadget_start()` 失败，报 `989.958s failed to enable ep0out`。由于 UDC 已绑定（`a600000.usb`）但 `state=not attached`，UG03 的 `endpointsChanged`/gadget 监听未触发重绑定，直到手动执行一次标准 Gadget 重置才恢复。


* **共因边界（不能一锅端）**：
* **#02 不能全归因于 #04 时钟计数**：Pin D 模式下 DP 占 2 lane、USB3 占 2 lane，但 **USB2 走独立 D+/D-（经 FSA4480）**，不依赖 QMP `pipe_clk`。实测 `port01`（USB2）出现 `Connected Disabled Link:Polling Change:CSC` 却无子设备，说明 USB2 物理连接已触发但枚举未推进，需独立排查扩展坞在 DP Alt Mode 下的内部切换、FSA4480 通道切换与 DWC3 xHCI 端口状态。
* **#36 边界**：Pin D（HBR2 × 2）已实显 `2560x1440@60`，证明 DP 链路本身可工作；但 2 lane HBR2 的物理带宽上限决定了不能由 EDID 列表直接外推 4K60。DP-only 补丁不适用于本机最终 Pin D 状态，且 `usb_init_count` 仅是软件引用计数，不能代表物理 PCS 已启用。
* **#05 边界**：仅复现一次且无崩溃日志，后两次先拔 HDMI 再回电脑未复现；#04 告警在不重启时同样出现，**不能将 #05 直接定性为 #04 导致**，必须等 #43 补齐日志后再验证。



#### 2. `#06 / #07 / #09 / #10 / #43`：事件先后与独立性

* **#43 是前置瓶颈**：实机 `max_reason=2`（仅 `KMSG_DUMP_OOPS`）且 `always_kmsg_dump=N`，导致正常/有序关机、重启或非 Oops 复位根本不写 `dmesg-ramoops`；而 `console-ramoops`（512 KiB）亦为空，说明存在“bootloader 清零 `0x9e400000`”或“用户态读走清理”两类可能。不先解 #43，#05 与 #09 的黑盒重启/关机都无法定责。
* **#06 与 #07 的先后与独立性**：
* 异常窗口内，#06 最早异常在 `4.819s`（`SNK_WAIT_CAPABILITIES`）-> `4.983s`（`SNK_UNATTACHED`）-> `4.990s`（`TOGGLING`），此后 CC/VBUS/attach 计数停在 3/1/3，供电离线。**为何 ADB 仍能连？** 因为 DWC3 默认 `peripheral` 模式，电脑直连提供 VBUS 且 USB2 D+/D- 独立完成高速枚举，不需要 Type-C CC 再次识别。
* #07 仅观察到 `pm8941_pwrkey_irq=0`，但无“确实按键”的证据，且同窗存在 `activityTimeoutWM=10000` 锁屏超时。虽然两者共享 `SPMI PMIC arb v5 -> PDC pin 1`（chained IRQ，父计数为 0 不代表死），但**目前不能合并为同源故障**，需在场短按验证。


* **#09 与 #10**：
* #09 历史上旧 Vendor 缺 3 张 charger 默认图，结合 `healthd_mode_charger.cpp` 逻辑，需先区分“原内核未关完”与“进入 charger 模式但无首份电池回调/绘制失败”，长按菜单可见不能区分这两者。
* #10 的确定缺陷是 `tb371fc_smb5_apsd_icl_ma` 将 `FLOAT (0x10)` 归入 1600mA 且 `set_icl_ma` 取大值；虽然 AICL 实际压回 500mA，但仍属策略错误。PPS 电荷泵因缺 MM8013 滤波窗口、硬件独立 OVP/OTP/限流响应时延及电芯规格，且离线模型在 2/4/8 样本滞后下仍有 80–500mV 过冲，**必须维持 `enable=0**`。



#### 3. `#11 / #12 / #13 / #15 / #47`：输入、合成与呈现路径

* **#47（最高优先）**：
* **坐标系**：`DisplayFrames 2944x1840 r=1` + `ROT_270` 逆映射后，`StatusBar frame=[1789,0][1840,2944]` 即横屏顶部 51px；`touchableRegion` 左右两段有效，中央留空不阻碍左右下拉。
* **旧日志定性**：`StatusBarEventForwardingModernization=enabled` + `SceneContainer=enabled` + `scroll_to_top=disabled` 时，`PhoneStatusBarViewController.kt:276` 明确 `setTouchEventHandler(null)`，因此 `PhoneStatusBarView: onTouch: No touch handler provided; eating gesture` 属于**现代分支的预期旧路径日志**，不能直接当成根因。
* **证明已切至正确显示 Shade 的两个决定性字段**：同一 `downTime` 下，(1) `SceneContainer` 的 `currentScene`（或 `transitionState`）已切换至 `Shade/QuickSettings`；(2) `NotificationShade` 窗口的 `displayId=0`（`layerStack=0`）且 `visible=true`（若 `displayId` 仍指向断开的外屏或 `LayerStack 2`，则锁定为显示归属残留）。


* **#11 / #12 / #13 / #15 路径切分**：
* **#11** 已证实存在两类晚呈现：GPU 组（提前仅 0.404ms、Binder 耗时 5.850ms）与 Display HAL 组（提前 5.972ms 建栅栏但晚 6.426ms 发信号），需用 `dma_fence_wait` 与 `msm_atomic_commit_tail` 切分是输入栅栏未就绪还是 DPU latch 晚。
* **#12** 字节码已确认存在边缘接管与阻尼逻辑，实测前不改代码。
* **#13** 现有样本被 ~320ms 早退 Home 污染，须录完整启动并区分“掉帧导致的非线性插值跨步”与“真坐标跳变”。
* **#15** SMMU `cb=13` 错误发生在 692.75s，早于 746s 跑分开始，已排除与跑分卡顿的直接因果。



#### 4. `#19 / #20 / #21 / #22 / #23`：媒体与显示能力边界

* **#20（P0）**：首次 `firmware fatal` 发生在“编码切回硬解”，属 V4L2/HFI session 析构与资源回收问题；而“失去恢复能力”是旧版缺 `venus.mdt` 等 11 份固件所致。FW06 已解决后者（恢复前提），但尚未在真实 fatal 后验证自动重载，也未彻底关闭前者（首次 fatal 诱因）。
* **#19**：底层 V4L2 与独立 Codec2 进程均已通过 1080p/2160p 编码与回解，距离正式发布只差正式服务组件注册、输入分配器（旧 HIDL 依赖清理）与普通 MediaCodec 客户端的 AVC 回归。
* **#21 / #22**：4K120 的 `ImageReader` 7200 帧不能代表真屏 120Hz 呈现；#22 第二段 HEVC 出现显式 GC 与慢更新，先用同片纯 Surface 播放对照即可证伪或坐实解码器责任。
* **#23**：解码层（HEVC Main10、P010、BT2020_PQ、静态 HDR10）已通，但 SurfaceFlinger `forceClientComposition=true` 且内屏 `hdrOutputType=SDR`、`supportedHdrTypes=[]`。第一处能力断点在 **HWC 能力声明与 DRM/双 DSI 面板输出层**，需核实硬件 10 bpc 与亮度路径，不靠改属性冒充。

#### 5. `#08`（Wi-Fi）四子问题逐项作答

* **08a（主动发现漏目标网络）**：**根因已明并有原生修复**。旧样本因 AP TSF 小于设备 uptime，导致 `WificondScannerImpl` 按 `NL80211_BSS_LAST_SEEN_BOOTTIME` 过滤掉目标。修复 `e880e6fcd` 在 `ath11k_mgmt_rx_event` 改用 `CLOCK_BOOTTIME` 后 10/10 有效扫描可见。**唯一缺口**：在相同 AP 时钟反例下完成 10 周期闭环验证。
* **08b（首次链路断流）**：旧亮屏压测顺序为“无线 ADB 失联 -> IPv4/IPv6 邻居不可达 -> 本地断开 -> RDDM”。**不能从最后的 RDDM 倒推首因**，且缺 AP 侧是否真正回包的证据。低扰动验证：在不触发主动扫描、不改变省电策略的前提下，用极低频单播 ARP/ICMP 探测（避免高频发包阻止芯片进省电模式）同步记录无线 TX/RX 完成、网关邻居状态与 AP 侧日志。
* **08c（RDDM 后恢复失败）**：`1937.596s MHI_CB_EE_RDDM` 后出现 `WMI_PEER_CREATE` 超时与 `STA entry (-11)`、`PMF QOS (-108)` 失败。需核查 `ath11k` 中 `reconfigure_on_crash`、`thermal_unregister`、`mac_op_start` 的 `conf_mutex` / `reconfigure_complete` 对象生命周期错配；**可推翻锁等待解释的另一条路径**：固件在 RDDM 重载后 MHI/WMI 通道未真正就绪（或硬件状态机卡在异常态），导致所有 WMI 命令直接超时返回 `-110/-108`，而非内核侧互斥锁死锁。WR01 仅验了正常 PCI 解绑/重绑（cooling 5->4->5），**未证明真 RDDM 恢复**。
* **08d（深睡唤醒与后台找回）**：实测 `ath11k` 缺运行时 `sched_scan_start/stop`，且系统软硬 PNO 开关均关。**已证伪的混淆**：PNO 缺失是“深睡/熄屏不主动扫描时无法自动找回”的原因，**不是**亮屏首次断流（08b）的原因。旧 NLO 候选因 47 个 ABI CRC 变化未上机，不计入在机能力。

---

### 四、核对与收口清单

* **已答题号（44 项全覆盖）**：01、02、03、04、05、06、07、08（含 08a/08b/08c/08d）、09、10、11、12、13、14、15、16、17、18、19、20、21、22、23、24、25、26、27、28、29、30、31、32、33、34、35、36、37、39、40、41、43、44、45、47。
* **遗漏题号**：无（按要求跳过 38、42、46）。
* **已证伪假设**：
1. #01：单纯“估算队列归零”导致大文件停传（反例：15/17 次恢复且成功空窗更长）。
2. #11：旧 `tc_flush` 7.016ms 峰值是 WR01 晚呈现主因（反例：WR01 最长仅 0.450ms）。
3. #15：显示侧 SMMU `cb=13` 错误导致跑分卡顿（反例：时间完全不重合）。
4. #05：#04 时钟告警可直接作为拔坞重启的充分定因（反例：不重启时同样出现）。
5. #08：PNO 缺失导致首次亮屏断流（反例：两者分属不同阶段与机制）。
6. #47：`PhoneStatusBarView: onTouch` 告警直接等于手势入口损坏（反例：现代转发开关开启时故意置空旧处理器）。


* **必须补充的最小证据**：
1. #47：同一 `downTime` 串联的 `SceneContainer` 场景状态与 `NotificationShade` 的 `displayId/layerStack/visible`。
2. #02/#04/#03：同 UG03 下角色包 vs DP 包接纯 USB2 外设的 PORTSC/QMP 日志，及 `__dwc3_gadget_start()` 返回值核对。
3. #43：受控重启前后 `console-ramoops` 是否曾生成（区分 bootloader 清零 vs 消费者清理）。
4. #06/#07：异常窗口内在场短按电源键的 SPMI 父/子中断同步增量。
5. #01：DP + UG03 同条件熄屏 OUT 复测与 LPM 状态。


* **可暂缓项**：
* **硬件/规格缺证挂起**：#10 PPS 电荷泵（保持 `enable=0`）、#24 HDR10+/加密 DRM、#27 A17 人脸识别（无合法引擎）、#41 切换 16 KiB 页、#45 实机 OTA/切槽。
* **低优先级/待外设在场**：#12（未实测拦截前不动 Launcher）、#28（USB-C 音频）、#30（exFAT 专用测试卡）、#31（手写笔）、#32（POGO 键盘）、#35（USB 网络共享）、#44（待 P0 收口后再跑完整长稳矩阵）。