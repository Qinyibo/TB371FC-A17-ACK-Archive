# Dot 接手复核：281 普通启动和加密数据
2026-12-05 约 10:02–10:04 UTC+08。

- 远端 `refs/heads/exp/ack156-hardware-qualification` 与工作树均为 `d3041329ebafbd63d781b34d3950f9a070dba94e`，检查时工作树干净。
- 候选 281 镜像独立重算 SHA-256：`ae16dbeccdcb928a4f616fd91e0a7a62013e5fe77374b77d7464998005e2d112`，与记录一致。
- USB 枚举：`18d1:4ee7`，TB371FC-UNIT-A 在原 TWRP / A 槽。只读电压 3967000 µV。采集前后均保持 recovery，没重启、没刷写。
- 真机独立读回，均与 281 基线吻合：  
  `boot_a 123f86d1650656ad2581687d59d5bc587b3948d6852ed8e667415dc501833626`  
  `dtbo_a d82c51b5b85c8a9c7d8a163d4fc24e61f7abbd93f5728a7235dcfb809e3b8b17`  
  `recovery_a 2fb51812b4625573a6ee654b093731a56720fde5a68fa9552acda6a8bd464fd7`
- 281 已有一轮：Fastboot 重启应答到 boot_completed 47.42 s，PIN 后 CE 解锁、CE/DE 摘要匹配。上述只读检查仅确认回退分区和镜像；不算第二轮启动，也不算拔线冷启动。
- 下一项：在同一条 Codex 线程内，先排除并行操作；重新检查预检、授权及回退路径，使用同一 281 镜像和既有加密 userdata 做复现，随后单列拔线冷启动与 enforcing 的未验收状态。
