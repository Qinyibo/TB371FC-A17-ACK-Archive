# TB371FC · DP01 交接

本地 504fd4e7b3f27375f5c9dc9f3b6dd271c8b8a7a0 修正文档 73 的 FSA4480 结论。实机仍为 SS03 + UG01，无刷写、无角色切换。证据目录 D:/capture/TB371FC-20261215-P0/USB3/DP01/，离线编译目录 /mnt/aosp17/tb371fc-p0-clock-1215/dp-link-01/。

- 同机 R108 DTB 的 DP AUX 引用解析为 I²C19 的 FSA4480@42，同时存在 PS5169@28。4.19 源码也会在 DP 链路建立前切换 FSA4480。A17 SS03 实机该总线关闭，不能据未枚举推定板上无此器件。尚缺器件 ID 读回、切换和实屏证据。
- 在 SS03 图上先加入 aux-sbu.dtsi，再单独叠加 displayport.dtsi。保留 HS、SS、PS5169、受电角色及 sink PDO。AUX 双向端点验证能拒绝故意断开的副本。仅离线 DTB，未生成 boot 包。未证实的 PS5169 电源、GPIO65 与外设供电均未改。
- 0012-fsa4480-propagate-route-errors.patch 是未入库的候选。两份独立编译得到相同的 114707d6cc18dfeb5ea1c9ccb66ea470f251e5e24fe609d791386ca8ad9d6e56，主机注入覆盖 48 组错误与恢复。check-fixed.log 中 AUX 120 模块、6854 导入，DP 121 模块、6892 导入。两组配置 290 项均零阻断，分别有 44 和 43 项待审。check-modules.log 是未修改上游驱动对照。
- 自检以 R108 运行时 phandle、旧驱动及 SS03 实测为准。候选删除忽略 I²C 返回值和配置前缓存更新的路径，以原生 Type-C switch 和 mux 事件为触发点。正反例见 graph.log 与 case.log。未验收真实硬件，不得发布能力或打包混刷。
- 后续先用已配对无线运行 USB3/Link01/typec_snapshot.py，区分带外接电源与无外接电源的扩展坞，按角色和 PD 合约决定下一轮。九项厂商 ELF 门禁仍挂起。
