# TB371FC · 只复核尚未定案的三项 · 2026-12-16

请独立复核下面三项。不再重复 01–11 的通用分析，不操作设备，不索取私人数据。设备为小新 Pad Pro 12.7 2023，SM8250-AC，AOSP 17 QPR2 + ACK 6.18.65。当前机上 WR01 boot + UG01 vendor。每项回答只给最有区分力的一次测试、能推翻假设的结果、涉及的源码函数。无证据请标明，不能拿其他机型参数作本机结论。要求原生、可复现，不加守护进程、不改 Android framework、不放宽温控或安全边界。

## 一、先核对新版快充反馈，保持电荷泵关闭

电池原始 MM8013 current_now 以 µA 表示，充入为负，已用 charge_now 的增减确认。Health V5 的接口已做符号转换。SMB1396 驱动直接读 mm8013，旧代码正负相反。候选只在驱动入口转为充入为正，CP_ACTIVE 净放电或零电流时不再请求升压，关键读写失败走既有停泵确认逻辑。板级 init 一直传 enable=0，当前设备参数 N。未修改硬件保护上限。

同一组合成高电流输入在旧逻辑得到升压请求，在新逻辑得到降压请求。主机用实际驱动的 poll 和 stop 控制流程、替代硬件 I/O 验证 18 个用例，包含电流方向、零值、过温、读写失败、输入限流和失效合约上限。两路径编译模块逐字节一致。未上机。仍待确认平均电流滞后、状态转换及冷却重入的交互。

请特别审查两件事。MM8013 的 CURRENT_NOW 实际来自 REG_AVERAGE_CURRENT，短时系统负载突变时，能否作为唯一的电池反馈？处于停泵确认或冷却时出现电源读数失效、PPS 请求失败，是否有可能重复进入启泵请求？请只给离线故障注入、可观察状态和应保持的安全不变量。不要给启泵命令、寄存器写入、快充电压电流设定或目标功率建议。

## 二、Launcher 横滑还需要区分的时间关系

旧 P0B04，144 Hz 竖屏，三次预热横滑同一 Launcher 图层。241 个唯一 surface_frame_token，15 个 Full/Partial 标记，0 个 Dropped Frame。15 帧中 12 帧应用按时完成，3 帧应用未按时。按 display_frame_token 关联 /system/bin/surfaceflinger，找到 15 个不同的显示帧，其中 9 个按时呈现，6 个晚呈现。两层不能混算。下面给出六个晚呈现帧，最后一列仅为时间窗内 drawLayers 切片的最大耗时，可能跨帧，未证明属于该 token。

| display token | SF 分类 | SF 时长 ms | drawLayers 窗口 ms |
|---|---|---:|---:|
| 47500 | GPU Deadline Missed | 15.322 | 6.502 |
| 50530 | GPU Deadline Missed | 22.267 | 8.149 |
| 53638 | GPU Deadline Missed | 15.349 | 6.856 |
| 48696 | Display HAL | 15.314 | 1.024 |
| 53740 | Display HAL | 15.342 | 2.808 |
| 54872 | Display HAL | 15.313 | 1.246 |

其余 9 个对应的应用标记为 7 个 SurfaceFlinger Scheduling、2 个 App Deadline Missed。另一个 App Deadline Missed 同时有 GPU Deadline Missed。机上 powerhint.json 的 ADPF_CPU 操作 TopAppUclampMin 和 Cpu4Min，不是单线程调节，暂不改。请给一条按真实帧身份关联 RenderEngine 工作、GPU fence、HWC present 与 vblank 的可靠办法，重点说明串流多帧在途时如何避免按同一时间窗错误配对。不能直接断定 6.94 ms 周期与 8.5 ms SF duration 冲突。历史数据不能代替 WR01 实测。

## 三、关机闪烁光标与离线充电资源

实机 vendor.charger 的服务入口、--charger、class charger 都在。实际二进制包含 /vendor/etc/res/images/default/，该目录下 charger/battery_scale.png、battery_fail.png、battery_overheat.png 全缺。系统目录仅有前两张。AOSP system/core/healthd/Android.bp 的 charger_res_images_vendor 正好交付三张到目标路径，已在板级 device.mk 补上该原生依赖。无 animation.txt 时 healthd_mode_charger.cpp 有内建默认动画定义。源码检查通过，尚未放进实机。旧光标现场没有完整末期日志。当前内核有 PSTORE_RAM 和 PSTORE_CONSOLE，ramoops 预留 1 MiB，console-size 512 KiB。最近 /sys/fs/pstore 已挂载但为空。

请确认 vendor charger 缺图片会影响绘制、输入事件循环和拔线关机中的哪几段。给一次有人值守时证据最充分的对照，区分原启动关机卡住、断电后新 charger 启动和纯显示失败。不要依赖固定延时脚本，不要把空 pstore、主机断连或下次手动开机产生的新 boot_id 当作决定性证据。

## 已查清，不再占用复核时间

原 Vendor 小 20 KiB 的差异已通过只恢复 SOURCE_DATE_EPOCH 实现字节级还原。新 FW06 的原 683 个对象均保留，额外安装 11 个 Venus 固件及其目录，双次构建一致，695 个对象无 unlabeled。仍是离线候选，不代表首次固件 fatal 已修复。
