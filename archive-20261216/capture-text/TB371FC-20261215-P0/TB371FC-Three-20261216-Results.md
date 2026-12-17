# TB371FC · 三项复核与待裁定问题 · 2026-12-16

目标为 SM8250-AC、AOSP 17 QPR2、ACK 6.18.65，当前启动组合 WR01 + UG01。只复核以下三项，请各给出最有价值的一个反例、最小观测和停止条件。暂不处理应用启动动画。不可实际操作设备，不改保护阈值，不提自动重启、定时脚本、框架绕过或降刷新率。

## 1. 快充电流与冷却状态机

电荷泵保持禁用。以下全部为主机离线测试，实际驱动轮询、停泵逻辑与合成 I/O 组合运行。不是实测充电波形。

- 第一版候选已统一 MM8013 充电电流方向。追加测试发现 CP_COOLDOWN 本应剩 115 个轮询周期，一次电量计读失败把它重新设为 10。第二版将已确认关断后的冷却处理提前，故障输入后正常递减到 114。冷却单位是轮询计数，不能当成严格秒数。
- 原有 18 组测试通过。固定 PD 回落分别连续返回 -ETIMEDOUT、-EAGAIN 各 150 轮，保留 CP_STOPPING，未重新启泵，回落被确认才进入冷却。常规冷却退出也已验。两个目录构建的 PPS 模块 SHA-256 同为 efafac7468cb721b1b927c0a2356d47ee569ede7e04e95d1e69532254e67dc66。没有装入在机 Vendor。
- MM8013 当前读自 REG_AVERAGE_CURRENT。在恒定电池电压和合成阶跃下，设置 2、4、8 个样本的一阶滞后参数，测到阶跃后仍有 1、4、10 次升压请求，累计最大增加 80、200、500 mV。这是合成读数下的软件请求，不是板端电压或实际过冲。独立的 OV 与 ILIM 输入测试有效。真实平均窗口、瞬态保护覆盖、负载变化边界未知。

问题：在无法证明电量计窗口前，哪些独立硬件反馈或规格是继续验收必需的？仅提安全审计与离线负例，禁止给启泵或提压操作。证据在 PPS-Feedback02/after.log、lag/lag.log、pps-feedback02.patch。

## 2. 最近任务横滑

按显示帧 token 连接历史 P0B04 的 241 个 Launcher 图层帧。15 个卡顿标记，12 个应用按时完成，9 个对应显示帧准时呈现，另 6 个晚呈现。以下不是新 WR01 现场，也不使用启动动画数据。

| SF token | 分类 | composite 内主线程 present ms | 同次 composite 内 RenderEngine 最长 tc_flush ms |
|---|---|---:|---:|
| 47500 | GPU Deadline Missed | 7.914 | 5.542 |
| 50530 | GPU Deadline Missed | 9.875 | 7.016 |
| 53638 | GPU Deadline Missed | 8.208 | 6.170 |
| 48696 | Display HAL | 1.874 | 0.221 |
| 53740 | Display HAL | 3.570 | 1.861 |
| 54872 | Display HAL | 2.983 | 0.247 |

SF 主线程沿 composite 的 token 和父子切片归属 present。跨线程 RenderEngine 只取完整落在该次 composite 的区间，尚缺 fence 的严格因果关联。50530 的主线程 drawLayers 仅约 0.013 ms，RenderEngine 的 REThreaded::drawLayers 为 8.149 ms，tc_flush 的 7.016 ms 均记录为 Running。不能将其直接解释为 GPU 执行时间。WR01 已核实 binder_transaction、dma_fence_signaled、drm_vblank_event 可见。

问题：怎样以极短的 WR01 数据确认 tc_flush 是 CPU 提交工作、忙等或排队反压？如何用 GPU 完成与实际 present fence 区分另三帧 Display HAL 晚呈现？不重复泛谈锁频。证据在 Frames-SF01/match-by-id.sql、frame-ids.csv、latency.csv、stage-sf.csv。

## 3. 正常关机与离线充电

旧 UG01 缺 Vendor 默认资源。板级 device.mk 已增加 AOSP 原生 charger_res_images_vendor。CHG01 为隔离的离线资源验证包，相对待验 FW06 仅增 4 目录和 3 张图，原 695 项不变，最终 702 项零 unlabeled，119 模块 6832 导入检查通过，VINTF COMPATIBLE，双打包一致。CHG01 110526464 B，SHA-256 200fffd02ec2d4a492e776fdfee18c931ff2bc9e47a825a9d36185042597464e。未重跑完整 Soong，未刷机。不可从 UG01 直接跨到 CHG01 后把结果只归因于图片。

本机 AOSP 的 Charger::OnInit 先 ev_init，再初始化显示；OnHeartbeat 在更新屏幕前处理按键与供电。HandlePowerSupplyState 在 have_battery_state_ 为假时直接返回。拔线关机默认 10 秒，当前正常系统没有设置覆盖值。长按电源处理默认 2 秒，还受供电、电量与启动配置约束。缺图不能单独说明为什么既不响应按键也不在拔线后关机。

问题：如何不写任何持久标记，区分未进入第二次启动、charger 进程失败、未收到首个电池回调和单纯绘制失败？缺日志时不要把屏幕熄灭、空 pstore 或重启后 boot_id 改变当作结论。需要有人值守才做真实关机。证据在 Charger-Resources01/verified/check.log。

自检：温控与停泵保护保留，旧的冷却期重复停泵路径已移除；板级资源通过标准模块声明，未向 ROM 增加诊断进程。以上仅报告已覆盖的层级。
