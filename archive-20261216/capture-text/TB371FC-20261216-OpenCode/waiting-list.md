# TB371FC 等待现场/授权清单（2026-12-16 rev131）

> 仅离线整理；所有隔离候选均未刷入。现场危险动作必须先获得当前会话明确在场/专项授权，刷前再做设备/哈希/回退核对与 Gemini 桌面 APP 双方复核。

| 题号 | 当前状态/已保留 | 等待条件 | 下一步最小动作 |
|---|---|---|---|
| #MEDIA32 | 真机已验，提交 `06eacc849` | 无 | 仅回归保护 |
| #04 | QMP01 已刷，USB/键盘通过；带坞 DP 未验 | 安全现场+物理坞/HDMI | 先查 QMP 告警/重复关钟，异常回退 KB01 |
| #36 | v2 隔离补丁 `4e0d2428…`，Gemini 判可保留；未上机 | 同 #04 安全条件 | 待安全现场做带坞 DP 单变量；`deinitialize_mainlink/host_phy_init` 返回值另案 |
| #03 | 诊断补丁 `daad6542…` 可保留，Gemini 判首选；未上机 | 安全现场/专项授权 | 采 set_ep_config/set_xfer_resource 失败步与 PHY/clock 状态；`core.c` soft_reset 另案 |
| #01 | `boot-lpm02.img` `75fe5ffe…` 隔离；未上机 | #03 诊断后 + 安全现场 | QMP01 vs LPM02 单变量大文件对照，不做分块/保活 |
| #05 | 离线审计完成；历史异常重启无同轮日志 | 机主在场+安全现场 | 先拔 HDMI→再断坞→回电脑，只读同步采集，异常即停 |
| #02 | 离线审计完成；Hub/DP 角色缺现场 | 安全现场+坞/HDMI | 同坞同向同供电 PORTSC/IRQ/DP/mux 只读采集 |
| #06 | 离线审计完成；APSD/供电异常缺原始寄存器 | 现场异常窗/电脑口电流表 | 只读 PMIC/TCPS 原始状态/IRQ/APSD，保持不写 PMIC、泵禁用 |
| #07 | 离线审计完成；缺同步物理短按 | 机主在场+安全现场 | 异常窗单次短按，采父 IRQ→pwrkey→event0→PowerManager→DSI/背光；不写 PMIC |
| #08 | 离线审计完成；08a 缺同反例、08b/c 缺自然 RDDM 日志、08d 缺深睡 3 轮/默认验证 | 自然异常窗/真实深睡/机主允许 | 只读取证，不诱导崩溃、不自动重绑、不与 #01/带坞混测 |
| #09 | CHG02 `af8ed7c3…` 静态门禁通过，Gemini 判需现场分流补证 | 有人值守关机与外供对照 | 纯电池关机→外供对照，采 bootmode/vendor.charger/末期内核日志/PMIC reset/VBUS/首回调/pstore |
| #10 | v2 `ce97c5e9…` 经 Gemini 确认可保留；`enable=0` | 电芯/滤波窗口/保护时延规格+专项授权 | 保持禁用；受控启用前 LOCKDEP 真并发验证，不抬压/启泵 |
| #43 | pstore/ramoops 空，RP01 已回退；无合规持久后端 | 安全现场/专项 | 主机侧实时转发+重启只读现场；未来 pstore/blk 另评审 |
| #APEX | 源码失败路径审计完成；缺失败启动日志 | 自然异常窗/专项 | 只读采 bootreason/history/pstore/apex/init 日志，不改系统/APEX |
| #HALL | 原生方案评估完成；旧 `/data/misc` 服务禁用 | #04/#36 安全条件+专项 | 产品化传感器→uinput SW_LID 桥，先无坞验证极性/抖动/键盘/41 传感器 |
| #37 | 离线审计完成；缺当前同启动全模块/运行时快照 | 设备在线只读授权 | 同 boot_id 核 uname、镜像哈希、/proc/modules、全模块 SHA/vermagic/导入、init 加载、lshal/init.svc/VINTF |
| #40 | 离线镜像/源码审计完成；缺完整 lshal/maps/VINTF 快照 | 设备在线只读授权 | 只读全量核对原生 HAL 与旧 HIDL 残留，不删私有依赖 |
| #41 | 当前确认 4 KiB；16 KiB 前置证据缺 | 专项目标 | 隔离只读 ELF PT_LOAD/OOT vermagic/EROFS/闭源库可装载评估，不改当前配置 |
| #47 | 候选补丁 `70a717cf…` + 7 项测试设计；未编译/未上机 | framework/InputDispatcher 专项授权 | 隔离 AOSP 树编译 libinputflinger/单测，通过后再评估 system 构建与回退，禁止与 #04 混刷 |
| #39 | 高价值 Kconfig 离线审计完成；无目标开启 | 具体故障/消费者证据+专项 | 单变量隔离候选过全部门禁，不一次套全套配置 |

- 当前共享台账：`D:/TB371FC-Project/hub.py status`，修订 `131`，无在途作业/无设备锁。
